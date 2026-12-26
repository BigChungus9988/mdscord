"""Finding tracks and their audio streams with yt-dlp."""

import asyncio
import io
import logging
import re
from pathlib import Path
from typing import Any, cast

import yt_dlp
from yt_dlp.utils import DownloadError

from ..core.config import Settings
from ..core.i18n import t
from ..host.youtube_cookies import SAVED_COOKIES_FILE, CookieError, Protect, load_text
from . import spotify
from .errors import TrackError
from .tracks import StreamInfo, Track

log = logging.getLogger(__name__)

EXTRACT_TIMEOUT = 60  # seconds
_URL_RE = re.compile(r"^https?://\S+$", re.IGNORECASE)
_PLAYLIST_TYPES = frozenset({"playlist", "multi_video"})

_AGE_HINT = (
    "18+ video: YouTube plays it only for a signed-in account. Take the YouTube cookies from "
    "Firefox (“YouTube cookies” in the program), then add it again."
)
# Substrings of yt-dlp error messages and what to tell the user. More specific ones go first.
_ERROR_HINTS: tuple[tuple[str, str], ...] = (
    (
        "not a bot",
        (
            "YouTube asks to confirm the request is not from a bot. Restart the bot "
            "to update yt-dlp, and if that doesn't help, take the YouTube cookies from "
            "Firefox (“YouTube cookies” in the program)."
        ),
    ),
    (
        "confirm your age",
        _AGE_HINT,
    ),
    (
        "inappropriate for some users",
        _AGE_HINT,
    ),
    ("private video", "This is a private video."),
    ("video is private", "This is a private video."),
    ("members-only", "This video is for channel members only."),
    ("not available in your country", "This video is not available in your country."),
    ("drm", "The track is DRM-protected and can't be played."),
    ("premieres in", "The premiere has not started yet."),
    ("live event will begin", "The stream has not started yet."),
    ("unsupported url", "This link is not supported."),
    ("unavailable", "The video is unavailable: it was deleted or made private."),
    ("http error 404", "There is nothing at this link."),
)


def is_url(text: str) -> bool:
    return bool(_URL_RE.match(text.strip()))


# yt-dlp starts its errors with "ERROR: [extractor] video id: ". The id is random letters
# that can spell a hint's word ("xDrM12345ab"), so it is left out of the search.
_ERROR_PREFIX_RE = re.compile(r"^\s*error:\s*\[[^\]]*\]\s*[\w-]+:\s*", re.IGNORECASE)
_ERROR_HINT_RES = tuple(
    (re.compile(rf"(?<![\w-]){re.escape(needle)}(?![\w-])"), text) for needle, text in _ERROR_HINTS
)


def humanize_error(message: str) -> str:
    lowered = _ERROR_PREFIX_RE.sub("", message.lower(), count=1)
    for needle, text in _ERROR_HINT_RES:
        if needle.search(lowered):
            return t(text)
    return t("Could not get the track. See the bot logs for details.")


def _duration(value: Any) -> int | None:
    try:
        return int(value) if value else None
    except TypeError, ValueError:
        return None


def _thumbnail(info: dict[str, Any]) -> str | None:
    if thumbnail := info.get("thumbnail"):
        return str(thumbnail)
    # yt-dlp sorts thumbnails from worst to best.
    for item in reversed(info.get("thumbnails") or []):
        if isinstance(item, dict) and item.get("url"):
            return str(item["url"])
    return None


def track_from_info(info: dict[str, Any], requester_id: int) -> Track | None:
    """Build a track from a full or flat yt-dlp info dict; None if it is not a playable item."""
    if info.get("_type") in _PLAYLIST_TYPES or info.get("ie_key") == "YoutubeTab":
        return None  # a nested playlist or a channel tab
    # In a fully extracted video "url" is the media stream, so the page URL wins.
    url = info.get("webpage_url") or info.get("original_url") or info.get("url")
    if not isinstance(url, str) or not url:
        return None
    if not is_url(url):
        if "Youtube" not in (info.get("ie_key"), info.get("extractor_key")):
            return None
        url = f"https://www.youtube.com/watch?v={url}"
    uploader = info.get("uploader") or info.get("channel")
    return Track(
        title=str(info.get("title") or url),
        url=url,
        requester_id=requester_id,
        duration=_duration(info.get("duration")),
        uploader=str(uploader) if uploader else None,
        thumbnail=_thumbnail(info),
        is_live=bool(info.get("is_live")) or info.get("live_status") == "is_live",
    )


def stream_from_info(info: dict[str, Any]) -> StreamInfo:
    url = info.get("url")
    acodec = info.get("acodec")
    headers = info.get("http_headers") or {}
    available_at = info.get("available_at")
    if not url:
        # Separate video and audio formats were selected: take the audio one.
        for fmt in info.get("requested_formats") or []:
            if fmt.get("acodec") not in (None, "none") and fmt.get("url"):
                url, acodec = fmt["url"], fmt.get("acodec")
                headers = fmt.get("http_headers") or headers
                available_at = fmt.get("available_at") or available_at
                break
    if not url:
        raise TrackError(t("This track has no audio."))
    return StreamInfo(
        url=str(url),
        acodec=acodec if isinstance(acodec, str) else None,
        http_headers={str(key): str(value) for key, value in headers.items()},
        available_at=float(available_at) if available_at else None,
    )


class _YtDlpLogger:
    """Sends yt-dlp output to the logging module instead of stdout."""

    def debug(self, msg: str) -> None:
        log.debug("%s", msg)

    def info(self, msg: str) -> None:
        log.debug("%s", msg)

    def warning(self, msg: str) -> None:
        log.warning("%s", msg)

    def error(self, msg: str) -> None:
        # Errors are raised as DownloadError as well and reported by the caller.
        log.debug("%s", msg)


def _saved_cookies_text(path: Path | None, unprotect: Protect | None) -> str | None:
    if path is None or not path.is_file():
        return None
    try:
        text = load_text(path, unprotect=unprotect)
    except CookieError as e:
        log.warning("The saved YouTube cookies are not used: %s", e)
        return None
    log.info("Using the YouTube cookies taken from the browser")
    return text


class TrackResolver:
    """Finds tracks by text or URL and resolves their audio streams."""

    def __init__(
        self,
        settings: Settings,
        *,
        saved_cookies: Path | None = Path(SAVED_COOKIES_FILE),
        unprotect: Protect | None = None,
    ) -> None:
        self._options: dict[str, Any] = {
            "format": "bestaudio/best",
            "noplaylist": True,  # a video opened from a playlist means just that video
            "playlistend": settings.max_playlist_size,
            "skip_download": True,
            "quiet": True,
            "noprogress": True,
            "socket_timeout": 15,
            "logger": _YtDlpLogger(),
        }
        # Cookies taken from the browser are decrypted into memory and win over a cookies file.
        self._cookies_text = _saved_cookies_text(saved_cookies, unprotect)
        if self._cookies_text is None and settings.cookies_file is not None:
            self._options["cookiefile"] = str(settings.cookies_file)
        self._pending: dict[Track, asyncio.Task[StreamInfo]] = {}
        self._playlist_size = settings.max_playlist_size
        self._spotify_fetch: spotify.Fetch = spotify.fetch_page

    async def search(self, query: str, requester_id: int) -> list[Track]:
        """Find tracks for a search query, a track URL or a playlist URL."""
        query = query.strip()
        if spotify.is_link(query):
            return await self._spotify(query, requester_id)
        url_given = is_url(query)
        # Playlists are listed flat (each track is resolved when its turn comes), while a text
        # search fully extracts its single result, so it can start playing right away.
        info = await self._extract(query if url_given else f"ytsearch1:{query}", flat=url_given)
        is_playlist = info.get("_type") in _PLAYLIST_TYPES
        entries = (info.get("entries") or []) if is_playlist else [info]

        tracks: list[Track] = []
        for entry in entries:
            if not isinstance(entry, dict) or not (track := track_from_info(entry, requester_id)):
                continue
            if entry.get("format_id") and entry.get("url"):
                track.set_stream(stream_from_info(entry))  # fully extracted: stream is ready
            tracks.append(track)

        if not tracks:
            raise TrackError(
                t("No tracks were found at this link.") if url_given else t("Nothing found.")
            )
        return tracks

    async def _spotify(self, link: str, requester_id: int) -> list[Track]:
        """A Spotify track, album or playlist: its names now, its sound from YouTube later."""
        try:
            async with asyncio.timeout(EXTRACT_TIMEOUT):
                found = await asyncio.to_thread(
                    spotify.look_up, link, fetch=self._spotify_fetch, limit=self._playlist_size
                )
        except TimeoutError as e:
            raise TrackError(t("The source takes too long to respond, please try again.")) from e
        log.info("Spotify %s: %d track(s)", link, len(found))
        return [
            Track(
                title=item.title,
                url=item.url,
                requester_id=requester_id,
                duration=item.duration,
                uploader=item.artist or None,
                thumbnail=item.thumbnail,
            )
            for item in found
        ]

    async def find_options(self, query: str, requester_id: int, limit: int = 5) -> list[Track]:
        """Several search results to choose from; their streams are resolved when they play."""
        query = query.strip()
        if spotify.is_link(query):
            return (await self._spotify(query, requester_id))[:limit]
        info = await self._extract(f"ytsearch{limit}:{query}", flat=True)
        tracks = [
            track
            for entry in info.get("entries") or []
            if isinstance(entry, dict) and (track := track_from_info(entry, requester_id))
        ]
        if not tracks:
            raise TrackError(t("Nothing found."))
        return tracks

    async def resolve_stream(self, track: Track) -> StreamInfo:
        """Return a playable stream for the track, reusing a recently resolved one."""
        if track.stream is not None and track.has_fresh_stream():
            return track.stream
        task = self._pending.get(track)
        if task is None:
            task = asyncio.create_task(self._resolve(track), name=f"resolve:{track.url}")
            self._pending[track] = task

            def forget(done: asyncio.Task[StreamInfo]) -> None:
                self._pending.pop(track, None)
                if not done.cancelled():
                    done.exception()  # mark as retrieved even if every waiter went away

            task.add_done_callback(forget)
        # Prefetch and playback may wait for the same task; one waiter giving up must not cancel it.
        return await asyncio.shield(task)

    async def _resolve(self, track: Track) -> StreamInfo:
        if spotify.is_link(track.url):
            return await self._resolve_spotify(track)
        info = await self._extract(track.url, flat=False)
        if info.get("_type") in _PLAYLIST_TYPES:
            raise TrackError(t("The link is a playlist or a channel, not a track."))
        stream = stream_from_info(info)
        # Flat search results can lack some metadata; fill it in from the full extraction.
        if full := track_from_info(info, track.requester_id):
            track.title = full.title
            track.duration = full.duration or track.duration
            track.uploader = full.uploader or track.uploader
            track.thumbnail = full.thumbnail or track.thumbnail
            track.is_live = full.is_live
        track.set_stream(stream)
        return stream

    async def _resolve_spotify(self, track: Track) -> StreamInfo:
        """A Spotify track plays from YouTube: the best match for its artist and title."""
        name = f"{track.uploader} - {track.title}" if track.uploader else track.title
        if not track.title or track.title == track.url:
            # Kept by an older window with no name: read it from Spotify first.
            found = await asyncio.to_thread(spotify.look_up, track.url, fetch=self._spotify_fetch)
            track.title, track.uploader = found[0].title, found[0].artist or track.uploader
            name = found[0].search
        info = await self._extract(f"ytsearch1:{name}", flat=False)
        entries = [entry for entry in info.get("entries") or [] if isinstance(entry, dict)]
        if not entries:
            raise TrackError(t("This Spotify track was not found on YouTube."))
        best = cast(dict[str, Any], entries[0])
        stream = stream_from_info(best)
        # The names stay Spotify's. The length is the video's: that is what plays (a video
        # can be longer than the song, and the progress bar and seeking follow the sound).
        if duration := _duration(best.get("duration")):
            track.duration = duration
        track.thumbnail = track.thumbnail or _thumbnail(best)
        track.is_live = False
        track.set_stream(stream)
        return stream

    async def _extract(self, target: str, *, flat: bool) -> dict[str, Any]:
        options = dict(self._options)
        if self._cookies_text is not None:
            # A fresh in-memory "file" each time: yt-dlp reads it and writes it back on close.
            options["cookiefile"] = io.StringIO(self._cookies_text)
        if flat:
            options["extract_flat"] = "in_playlist"

        def run() -> dict[str, Any] | None:
            # yt-dlp's own TypedDicts are stricter than the free-form dicts it really returns.
            with yt_dlp.YoutubeDL(cast(Any, options)) as ydl:
                return cast(dict[str, Any] | None, ydl.extract_info(target, download=False))

        try:
            async with asyncio.timeout(EXTRACT_TIMEOUT):
                # yt-dlp is blocking: run it in a thread so the bot keeps its Discord connection.
                info = await asyncio.to_thread(run)
        except TimeoutError as e:
            raise TrackError(t("The source takes too long to respond, please try again.")) from e
        except DownloadError as e:
            log.warning("yt-dlp could not extract %s: %s", target, e)
            raise TrackError(humanize_error(str(e))) from e
        except Exception as e:
            log.exception("Unexpected yt-dlp failure for %s", target)
            raise TrackError(t("Could not get the track. See the bot logs for details.")) from e
        if not info:
            raise TrackError(t("Nothing found."))
        return info
