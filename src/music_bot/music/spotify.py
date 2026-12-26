"""Spotify links: the names of the tracks, read from Spotify's public pages.

Spotify gives out no sound, so a Spotify track plays from YouTube: the bot reads the track's
title and artist from the page that Spotify shows to anyone (the embed player, which needs no
key and no sign-in), and looks them up on YouTube when the track's turn comes. An album or a
playlist gives its list of tracks the same way.
"""

import html
import json
import re
import urllib.request
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any, cast

from ..core.i18n import t
from .errors import TrackError

# open.spotify.com/track/<id>, also with a language part (/intl-de/) and ?si=...;
# spotify:track:<id> as the desktop app copies it.
_LINK_RE = re.compile(
    r"^(?:https?://)?open\.spotify\.com/(?:intl-[a-z]{2}(?:-[a-z]{2})?/)?(?:embed/)?"
    r"(?P<kind>[a-z]+)/(?P<id>[A-Za-z0-9]+)",
    re.IGNORECASE,
)
_URI_RE = re.compile(r"^spotify:(?P<kind>[a-z]+):(?P<id>[A-Za-z0-9]+)$", re.IGNORECASE)
_TRACK_URI_RE = re.compile(r"^spotify:track:(?P<id>[A-Za-z0-9]+)$")
LISTS = ("album", "playlist")
KINDS = ("track", *LISTS)
TIMEOUT = 10
MAX_PAGE_BYTES = 3 * 1024 * 1024
# A page as a browser asks for it: Spotify answers a bare client with a sign-in page.
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0 Safari/537.36"
    ),
    "Accept-Language": "en",
}
_NEXT_DATA_RE = re.compile(
    r'<script[^>]+id="__NEXT_DATA__"[^>]*>(?P<json>.*?)</script>', re.DOTALL | re.IGNORECASE
)
_META_RE = re.compile(r"<meta\s+[^>]*>", re.IGNORECASE)
_ATTR_RE = re.compile(r'([a-zA-Z:_-]+)\s*=\s*"([^"]*)"')

Fetch = Callable[[str], str]


@dataclass(frozen=True)
class SpotifyTrack:
    title: str
    artist: str
    url: str  # the track's page on Spotify (it plays from YouTube)
    duration: int | None = None  # seconds
    thumbnail: str | None = None

    @property
    def search(self) -> str:
        """What to look up on YouTube."""
        return f"{self.artist} - {self.title}" if self.artist else self.title


def parse_link(text: str) -> tuple[str, str] | None:
    """("track", id), ("album", id), ... for a Spotify link; None for anything else."""
    text = text.strip()
    match = _LINK_RE.match(text) or _URI_RE.match(text)
    return (match["kind"].lower(), match["id"]) if match else None


def is_link(text: str) -> bool:
    return parse_link(text) is not None


def track_url(track_id: str) -> str:
    return f"https://open.spotify.com/track/{track_id}"


def fetch_page(url: str) -> str:
    request = urllib.request.Request(url, headers=_HEADERS)
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        data = response.read(MAX_PAGE_BYTES + 1)
    return data[:MAX_PAGE_BYTES].decode("utf-8", errors="replace")


def _dicts(node: object) -> Iterator[dict[str, Any]]:
    """Every dict in a JSON tree, outer ones first."""
    stack = [node]
    while stack:
        item = stack.pop(0)
        if isinstance(item, dict):
            found = cast(dict[str, Any], item)
            yield found
            stack.extend(found.values())
        elif isinstance(item, list):
            stack.extend(cast(list[object], item))


def _text(value: object) -> str:
    return " ".join(str(value).split()) if isinstance(value, str) else ""


def _artists(entity: dict[str, Any]) -> str:
    names = [
        _text(artist.get("name"))
        for artist in entity.get("artists") or []
        if isinstance(artist, dict)
    ]
    return ", ".join(name for name in names if name) or _text(entity.get("subtitle"))


def _seconds(entity: dict[str, Any]) -> int | None:
    value = entity.get("duration")
    if isinstance(value, dict):  # {"totalMilliseconds": ...}
        value = cast(dict[str, Any], value).get("totalMilliseconds")
    if isinstance(value, int | float) and value > 0:
        return round(value / 1000)
    return None


def _cover(entity: dict[str, Any]) -> str | None:
    for key in ("visualIdentity", "coverArt", "images"):
        for item in _dicts(entity.get(key)):
            url = item.get("url")
            if isinstance(url, str) and url.startswith("https://"):
                return url
    return None


def _meta(page: str) -> dict[str, str]:
    found: dict[str, str] = {}
    for tag in _META_RE.findall(page):
        attrs = dict(_ATTR_RE.findall(tag))
        key = attrs.get("property") or attrs.get("name")
        if key and "content" in attrs:
            found.setdefault(key, html.unescape(attrs["content"]))
    return found


def _track_entity(data: object, item_id: str) -> dict[str, Any] | None:
    """The track itself in the page's data: by its own id, else the first track there."""
    tracks = [entity for entity in _dicts(data) if entity.get("type") == "track"]
    own = f"spotify:track:{item_id}"
    for entity in _dicts(data):
        if entity.get("uri") == own and (entity.get("name") or entity.get("title")):
            return entity
    return tracks[0] if tracks else None


def tracks_from_page(page: str, kind: str, item_id: str) -> list[SpotifyTrack]:
    """The tracks named on Spotify's embed page of a track, an album or a playlist."""
    tracks: list[SpotifyTrack] = []
    data: object = None
    if match := _NEXT_DATA_RE.search(page):
        try:
            data = json.loads(match["json"])
        except ValueError:
            data = None
    for entity in _dicts(data) if kind in LISTS else ():
        if isinstance(entity.get("trackList"), list):
            cover = _cover(entity)
            for item in cast(list[object], entity["trackList"]):
                if not isinstance(item, dict):
                    continue
                row = cast(dict[str, Any], item)
                title = _text(row.get("title") or row.get("name"))
                uri = _TRACK_URI_RE.match(str(row.get("uri", "")))
                if not title or uri is None:
                    continue  # a podcast episode or a track Spotify does not offer here
                tracks.append(
                    SpotifyTrack(title, _artists(row), track_url(uri["id"]), _seconds(row), cover)
                )
            return tracks
    entity = _track_entity(data, item_id) if kind == "track" else None
    if entity and (title := _text(entity.get("name") or entity.get("title"))):
        artist, cover = _artists(entity), _cover(entity)
        return [SpotifyTrack(title, artist, track_url(item_id), _seconds(entity), cover)]
    if kind == "track":
        # No data in the page (a new layout): its preview tags still name the track.
        meta = _meta(page)
        title = meta.get("og:title", "").strip()
        if title:
            # "Artist · Song · 2020" (the track's page) or "Song · Artist" (the embed)
            parts = [part.strip() for part in meta.get("og:description", "").split("·")]
            artist = next((part for part in parts if part and part != title), "")
            artist = meta.get("music:musician_description", artist)
            return [SpotifyTrack(title, artist, track_url(item_id), None, meta.get("og:image"))]
    return tracks


def look_up(link: str, *, fetch: Fetch = fetch_page, limit: int = 100) -> list[SpotifyTrack]:
    """The tracks of a Spotify link. Blocking: run it in a thread."""
    parsed = parse_link(link)
    if parsed is None:
        raise TrackError(t("This link is not supported."))
    kind, item_id = parsed
    if kind not in KINDS:
        raise TrackError(
            t(
                "Only Spotify tracks, albums and playlists can be played (not artists or "
                "podcasts). Send a link to a track, an album or a playlist."
            )
        )
    pages = [f"https://open.spotify.com/embed/{kind}/{item_id}"]
    if kind == "track":
        pages.append(track_url(item_id))  # its own page, for the preview tags
    for page_url in pages:
        try:
            page = fetch(page_url)
        except OSError, ValueError:
            continue
        if found := tracks_from_page(page, kind, item_id):
            return found[:limit]
    if kind == "album":
        raise TrackError(
            t("Could not read the tracks of this Spotify album. Send them one by one.")
        )
    if kind == "playlist":
        raise TrackError(
            t(
                "Could not read the tracks of this Spotify playlist: it may be private. Make it "
                "public, or send the tracks one by one."
            )
        )
    raise TrackError(t("Could not read this track on Spotify. Type its name instead."))
