"""Recently played tracks and saved playlists, kept by the window on this computer.

They live in library.json in the runtime folder (next to the logs), so a code update or a
new client exe keeps them. Only titles and links are kept: nothing secret.
"""

import contextlib
import json
import os
import time
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, cast

from .remote import TRACKS_LIMIT, TrackInfo, tracks_from

FILE_NAME = "library.json"
HISTORY_LIMIT = 100
PLAYLISTS_LIMIT = 50
NAME_LIMIT = 80
# On Windows a file can't be replaced while another program has it open (OneDrive, an
# antivirus scan): such a clash lasts a moment, so try again a few times.
_REPLACE_DELAYS = (0.02, 0.05, 0.1, 0.2)


@dataclass(frozen=True)
class Playlist:
    name: str
    tracks: tuple[TrackInfo, ...]


def _same(one: TrackInfo, other: TrackInfo) -> bool:
    return bool(one.url) and one.url == other.url


def _keep(track: TrackInfo) -> TrackInfo:
    """The track as it is kept: the bot's queue id means nothing later."""
    return TrackInfo(
        id="",
        title=track.title,
        url=track.url,
        duration=track.duration,
        uploader=track.uploader,
        thumbnail=track.thumbnail,
        is_live=track.is_live,
        added_by=track.added_by,
    )


class Library:
    def __init__(self, folder: Path) -> None:
        self.path = folder / FILE_NAME
        self.history: list[TrackInfo] = []
        self.playlists: list[Playlist] = []
        self.load()

    def load(self) -> None:
        try:
            data: object = json.loads(self.path.read_text(encoding="utf-8"))
        except OSError:
            data = {}
        except ValueError:
            # A broken file (edited by hand, a disk error) would be overwritten by the next
            # save and the saved playlists lost with it: keep it beside, under another name.
            self._set_aside()
            data = {}
        if not isinstance(data, dict):
            data = {}
        found = cast(dict[str, Any], data)
        self.history = list(tracks_from(found.get("history")))[:HISTORY_LIMIT]
        self.playlists = []
        items = found.get("playlists")
        for item in cast(list[object], items) if isinstance(items, list) else []:
            if not isinstance(item, dict):
                continue
            entry = cast(dict[str, Any], item)
            name = str(entry.get("name", "")).strip()[:NAME_LIMIT]
            tracks = tracks_from(entry.get("tracks"))[:TRACKS_LIMIT]
            if name and tracks:
                self.playlists.append(Playlist(name, tracks))
        del self.playlists[PLAYLISTS_LIMIT:]

    def _set_aside(self) -> None:
        broken = self.path.with_name(f"{self.path.name}.broken-{time.strftime('%Y%m%d-%H%M%S')}")
        with contextlib.suppress(OSError):
            os.replace(self.path, broken)

    def save(self) -> None:
        data = {
            "history": [asdict(track) for track in self.history],
            "playlists": [
                {"name": playlist.name, "tracks": [asdict(track) for track in playlist.tracks]}
                for playlist in self.playlists
            ],
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_name(f".{self.path.name}.{uuid.uuid4().hex}.tmp")
        try:
            temporary.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
            for delay in _REPLACE_DELAYS:
                try:
                    os.replace(temporary, self.path)
                    return
                except PermissionError:
                    time.sleep(delay)
            os.replace(temporary, self.path)
        except BaseException:
            with contextlib.suppress(OSError):
                temporary.unlink()
            raise

    # ----- history -----

    def record(self, track: TrackInfo) -> bool:
        """Put a track that started playing at the top; False if nothing changed."""
        if not track.url or (self.history and _same(self.history[0], track)):
            return False
        self.history = [_keep(track)] + [item for item in self.history if not _same(item, track)]
        del self.history[HISTORY_LIMIT:]
        self.save()
        return True

    def clear_history(self) -> None:
        self.history = []
        self.save()

    # ----- playlists -----

    def find(self, name: str) -> Playlist | None:
        key = name.strip().casefold()
        return next((item for item in self.playlists if item.name.casefold() == key), None)

    def save_playlist(self, name: str, tracks: list[TrackInfo]) -> Playlist:
        """Save under this name; a playlist with the same name is replaced, in its place."""
        name = name.strip()[:NAME_LIMIT]
        kept = tuple(_keep(track) for track in tracks if track.url)[:TRACKS_LIMIT]
        if not name:
            raise ValueError("a playlist needs a name")
        if not kept:
            raise ValueError("a playlist needs tracks")
        playlist = Playlist(name, kept)
        old = self.find(name)
        if old is not None:
            self.playlists[self.playlists.index(old)] = playlist
        else:
            if len(self.playlists) >= PLAYLISTS_LIMIT:
                raise ValueError("too many playlists")
            self.playlists.append(playlist)
        self.save()
        return playlist

    def delete_playlist(self, name: str) -> None:
        old = self.find(name)
        if old is not None:
            self.playlists.remove(old)
            self.save()
