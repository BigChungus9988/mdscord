"""Requests from the window to the bot running on the same computer: play a link, pause, next.

The window writes a request file into <runtime>/remote/requests; the bot picks it up within a
second, does it and writes the answer into <runtime>/remote/replies. The bot also keeps
<runtime>/remote/state.json up to date: what plays, whether it is paused, and the voice channels
the window can offer when the bot is not in one, the queue, the position in the track and the
volume. Only files on this computer are involved, so it
works on the computer that hosts the bot and nowhere else.
"""

import contextlib
import json
import os
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal, cast, get_args

Action = Literal[
    "play_now",
    "enqueue",
    "toggle_pause",
    "next",
    "previous",
    "move",  # track (id), index (where it was, a hint), value (where to put it, 0-based)
    "remove",  # track (id), index (a hint)
    "seek",  # value: seconds into the current track
    "volume",  # value: 0 to 100
    "search",  # query; the reply lists what was found
    "shuffle",  # the tracks waiting in a random order
    "queue",  # the reply lists the current track and the whole queue (the state has its start)
    "loop",  # query: what to repeat, "off", "track" or "queue" (as /loop in Discord)
    "clear",  # the tracks waiting are taken out of the queue; the current one plays on
]
# What /loop and the window's repeat button can set.
LOOP_MODES = ("off", "track", "queue")
ACTIONS: frozenset[str] = frozenset(get_args(Action))

# A Discord username is at most 32 characters; the window's name is kept short too.
ADDED_BY_LIMIT = 40
# The bot rewrites the state at least this often while it runs; older state means it is gone.
STATE_REFRESH_SECONDS = 5.0
STATE_STALE_SECONDS = 15.0
# A request nobody picked up for this long is from before the bot started: drop it.
REQUEST_EXPIRY_SECONDS = 30.0
# How much of the queue the state shows the window (rewritten every few seconds, so it stays
# small); the whole queue comes in the reply to a "queue" request.
QUEUE_LIMIT = 50
# How many tracks one request may carry: a saved playlist from the window.
TRACKS_LIMIT = 200


@dataclass(frozen=True)
class TrackInfo:
    id: str
    title: str
    url: str = ""
    duration: int = 0  # seconds; 0 when unknown
    uploader: str = ""
    thumbnail: str = ""
    is_live: bool = False
    added_by: str = ""  # a Discord username, or the name typed in the window


@dataclass(frozen=True)
class RemoteRequest:
    action: Action
    query: str = ""
    channel_id: int = 0  # the voice channel to join when the bot is not in one
    track: str = ""  # a track's id, for move and remove
    index: int = 0
    value: float = 0.0
    # play_now and enqueue with known tracks (history, a saved playlist): no search needed.
    tracks: tuple[TrackInfo, ...] = ()
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    created: float = field(default_factory=time.time)


@dataclass(frozen=True)
class RemoteReply:
    id: str
    ok: bool
    text: str
    results: tuple[TrackInfo, ...] = ()  # what a search found, or the whole queue


@dataclass(frozen=True)
class VoiceChannelInfo:
    id: int
    name: str
    guild: str
    listeners: int = 0


@dataclass(frozen=True)
class RemoteState:
    updated: float = 0.0
    in_voice: bool = False  # the bot is in a voice channel
    channel: str = ""  # which one
    now_playing: str = ""  # the current track's title
    paused: bool = False
    has_previous: bool = False
    queued: int = 0
    channels: tuple[VoiceChannelInfo, ...] = ()
    current: TrackInfo | None = None
    position: float = 0.0  # seconds into the current track when the state was written
    # The position goes on with the clock from `updated`. False while the track loads or
    # restarts after a seek (and while paused): the window then keeps it where it is.
    moving: bool = True
    can_seek: bool = False
    volume: int = 100  # percent
    queue: tuple[TrackInfo, ...] = ()  # the first QUEUE_LIMIT tracks waiting
    # The last track that was skipped (it could not be played) and why, and when (time.time()).
    problem: str = ""
    problem_at: float = 0.0
    loop: str = "off"  # what repeats: "off", "track" or "queue" (LOOP_MODES)

    def is_fresh(self, now: float | None = None) -> bool:
        return (now if now is not None else time.time()) - self.updated < STATE_STALE_SECONDS


def sort_channels(channels: list[VoiceChannelInfo]) -> list[VoiceChannelInfo]:
    """Channels with people in them first, the busiest first; the rest keep their order."""
    order = {id(channel): number for number, channel in enumerate(channels)}
    return sorted(channels, key=lambda channel: (-channel.listeners, order[id(channel)]))


# On Windows a file can't be replaced while someone has it open: the window reads state.json
# several times a second. Such a clash lasts a moment, so try again a few times.
_REPLACE_DELAYS = (0.01, 0.02, 0.04, 0.08)


def _write_json(path: Path, data: dict[str, Any]) -> None:
    """Write so that a reader never sees half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        temporary.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        for delay in _REPLACE_DELAYS:
            try:
                os.replace(temporary, path)
                return
            except PermissionError:
                time.sleep(delay)
        os.replace(temporary, path)
    except BaseException:
        with contextlib.suppress(OSError):
            temporary.unlink()  # never leave the half-written copy behind
        raise


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError, ValueError:
        return None
    return cast(dict[str, Any], data) if isinstance(data, dict) else None


def _track_from(item: object) -> TrackInfo | None:
    if not isinstance(item, dict):
        return None
    data = cast(dict[str, Any], item)
    try:
        return TrackInfo(
            id=str(data["id"]),
            title=str(data.get("title", "")),
            url=str(data.get("url", "")),
            duration=int(data.get("duration") or 0),
            uploader=str(data.get("uploader") or ""),
            thumbnail=str(data.get("thumbnail") or ""),
            is_live=bool(data.get("is_live", False)),
            added_by=str(data.get("added_by") or "")[:ADDED_BY_LIMIT],
        )
    except KeyError, TypeError, ValueError:
        return None


def tracks_from(items: object) -> tuple[TrackInfo, ...]:
    if not isinstance(items, list):
        return ()
    return tuple(
        track for item in cast(list[object], items) if (track := _track_from(item)) is not None
    )


def _request_from(data: dict[str, Any]) -> RemoteRequest | None:
    action = data.get("action")
    if action not in ACTIONS:
        return None
    try:
        return RemoteRequest(
            action=cast(Action, action),
            query=str(data.get("query", ""))[:300],
            channel_id=int(data.get("channel_id", 0)),
            track=str(data.get("track", ""))[:64],
            index=int(data.get("index", 0)),
            value=float(data.get("value", 0.0)),
            tracks=tracks_from(data.get("tracks"))[:TRACKS_LIMIT],
            id=str(data["id"]),
            created=float(data["created"]),
        )
    except KeyError, TypeError, ValueError:
        return None


def _state_from(data: dict[str, Any]) -> RemoteState:
    channels: list[VoiceChannelInfo] = []
    for item in data.get("channels", []):
        with contextlib.suppress(KeyError, TypeError, ValueError):
            channels.append(
                VoiceChannelInfo(
                    id=int(item["id"]),
                    name=str(item["name"]),
                    guild=str(item.get("guild", "")),
                    listeners=int(item.get("listeners", 0)),
                )
            )
    return RemoteState(
        updated=float(data.get("updated", 0.0)),
        in_voice=bool(data.get("in_voice", False)),
        channel=str(data.get("channel", "")),
        now_playing=str(data.get("now_playing", "")),
        paused=bool(data.get("paused", False)),
        has_previous=bool(data.get("has_previous", False)),
        queued=int(data.get("queued", 0)),
        channels=tuple(channels),
        current=_track_from(data.get("current")),
        position=float(data.get("position", 0.0)),
        moving=bool(data.get("moving", True)),
        can_seek=bool(data.get("can_seek", False)),
        volume=int(data.get("volume", 100)),
        queue=tracks_from(data.get("queue")),
        problem=str(data.get("problem", ""))[:500],
        problem_at=float(data.get("problem_at", 0.0)),
        loop=loop if (loop := str(data.get("loop", "off"))) in LOOP_MODES else "off",
    )


class Mailbox:
    """The remote folder in the runtime folder, used from both sides."""

    def __init__(self, runtime_dir: Path) -> None:
        self.folder = runtime_dir / "remote"
        self.requests = self.folder / "requests"
        self.replies = self.folder / "replies"
        self.state_path = self.folder / "state.json"

    # ----- the window's side -----

    def send(self, request: RemoteRequest) -> str:
        _write_json(self.requests / f"{request.id}.json", asdict(request))
        return request.id

    def take_reply(self, request_id: str) -> RemoteReply | None:
        path = self.replies / f"{request_id}.json"
        data = _read_json(path)
        if data is None:
            return None
        with contextlib.suppress(OSError):
            path.unlink()
        return RemoteReply(
            request_id,
            bool(data.get("ok")),
            str(data.get("text", "")),
            tracks_from(data.get("results")),
        )

    def read_state(self) -> RemoteState | None:
        """What the bot reported last; None when no bot is running here."""
        data = _read_json(self.state_path)
        if data is None:
            return None
        state = _state_from(data)
        return state if state.is_fresh() else None

    # ----- the bot's side -----

    def take_requests(self, now: float | None = None) -> list[RemoteRequest]:
        """Pending requests, oldest first; they are removed. Broken and stale ones are dropped."""
        now = now if now is not None else time.time()
        found: list[RemoteRequest] = []
        try:
            paths = list(self.requests.glob("*.json"))
        except OSError:
            return []
        for path in paths:
            data = _read_json(path)
            with contextlib.suppress(OSError):
                path.unlink()
            request = _request_from(data) if data is not None else None
            if request is not None and now - request.created < REQUEST_EXPIRY_SECONDS:
                found.append(request)
        return sorted(found, key=lambda request: request.created)

    def reply(self, reply: RemoteReply) -> None:
        _write_json(
            self.replies / f"{reply.id}.json",
            {"ok": reply.ok, "text": reply.text, "results": [asdict(r) for r in reply.results]},
        )

    def write_state(self, state: RemoteState) -> None:
        _write_json(self.state_path, asdict(state))

    def clear(self) -> None:
        """Forget everything: the bot starts or stops."""
        with contextlib.suppress(OSError):
            self.state_path.unlink()
        for folder in (self.requests, self.replies):
            with contextlib.suppress(OSError):
                for path in folder.iterdir():
                    with contextlib.suppress(OSError):
                        path.unlink()
