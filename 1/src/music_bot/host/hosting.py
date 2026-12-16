"""Who hosts the bot right now: one token, several computers, no server of our own.

Everybody's copy of the program shares one bot token. If two of them connected to Discord
at once, the bot would answer every command twice. So the copies agree on a single host
through one service message that the bot keeps in a Discord channel (by default, its direct
messages with the owner of the bot application):

* The host writes its name and a heartbeat into the message every `BEAT_SECONDS`.
* Before starting, a copy reads the message. If someone else hosts and their heartbeat is
  fresh, it does not start. A heartbeat older than `STALE_SECONDS` means that the host's
  computer went to sleep or crashed, and the bot is free.
* Taking the bot over is a request written into the same message. The host sees it on its
  next heartbeat, stops its bot gracefully and marks the message free; then the requester
  claims it.

Times come from Discord itself (the Date header of its answers), so wrong clocks on the
computers do not matter.
"""

import contextlib
import json
import re
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, replace
from email.utils import parsedate_to_datetime
from typing import Any, Literal, Protocol

from ..core.i18n import t
from .token_setup import bot_id_from_token

API = "https://discord.com/api/v10"
_USER_AGENT = "DiscordBot (music-bot hosting, 0.1)"

# The host refreshes its heartbeat this often.
BEAT_SECONDS = 20.0
# A heartbeat this old means the host is gone.
STALE_SECONDS = 90.0
# After writing a claim, wait this long and read again: of two simultaneous claims, the one
# written last wins and the other copy backs off.
CLAIM_SETTLE_SECONDS = 2.5
# How long a takeover waits for the host to let go.
TAKEOVER_TIMEOUT = STALE_SECONDS + 15.0
TAKEOVER_POLL_SECONDS = 3.0

# How many pages of 100 messages to look through for an unpinned service message.
FIND_PAGES = 10

_MARKER = "MB1 "
_DATA_RE = re.compile(r"`MB1 (\{.*\})`")
_NAME_MAX = 32


class BoardError(Exception):
    """The service message could not be read or written; the text says why, for people."""


def clean_name(name: str) -> str:
    """A host name that fits the message: one line, no backticks, not too long."""
    text = " ".join(name.replace("`", "'").split())
    return text[:_NAME_MAX] or t("no name")


@dataclass(frozen=True)
class Record:
    """What the service message says. `host is None` means nobody hosts."""

    host: str | None = None
    session: str | None = None
    since: float = 0.0
    beat: float = 0.0
    takeover_name: str | None = None
    takeover_session: str | None = None

    def to_json(self) -> str:
        data: dict[str, Any] = {
            "host": self.host,
            "session": self.session,
            "since": round(self.since),
            "beat": round(self.beat),
        }
        if self.takeover_session is not None:
            data["takeover"] = {"name": self.takeover_name, "session": self.takeover_session}
        return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


def _escape_markdown(text: str) -> str:
    return re.sub(r"([\\*_~|>#\[\]()-])", r"\\\1", text)


def render(record: Record) -> str:
    """The text of the service message: readable for people, parseable for the program."""
    if record.host is None:
        headline = t("🔇 Nobody is hosting the bot right now.")
    else:
        headline = t(
            "🎵 The music is hosted by **{host}** (since <t:{since}:t>).",
            host=_escape_markdown(record.host),
            since=round(record.since),
        )
        if record.takeover_name:
            headline += t(
                "\n↪️ {takeover_name} asks to hand over the bot.",
                takeover_name=_escape_markdown(record.takeover_name),
            )
    return t(
        "{headline}\n-# Music Bot service message: the programs use it to see who "
        "hosts the bot. Don't delete it.\n`{MARKER}{value}`",
        headline=headline,
        MARKER=_MARKER,
        value=record.to_json(),
    )


def parse(content: str) -> Record | None:
    """Read the service message back; None if it is not one."""
    match = _DATA_RE.search(content)
    if match is None:
        return None
    try:
        data = json.loads(match[1])
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    takeover = data.get("takeover")
    takeover = takeover if isinstance(takeover, dict) else {}

    def text(value: object) -> str | None:
        return str(value) if isinstance(value, str) and value else None

    def number(value: object) -> float:
        return float(value) if isinstance(value, int | float) else 0.0

    host = text(data.get("host"))
    return Record(
        host=host,
        session=text(data.get("session")) if host else None,
        since=number(data.get("since")),
        beat=number(data.get("beat")),
        takeover_name=text(takeover.get("name")),
        takeover_session=text(takeover.get("session")),
    )


class Board(Protocol):
    """Where the record lives. `read` also returns the current time on Discord's clock."""

    def read(self) -> tuple[Record, float]: ...

    def write(self, record: Record) -> None: ...


class DiscordBoard:
    """The record in a message the bot keeps in a Discord channel, through the REST API.

    Without a channel ID the bot uses its direct messages with the owner of the bot
    application: nobody else sees them, and no channel has to be set up.
    """

    def __init__(
        self,
        token: str,
        *,
        channel_id: int | None = None,
        timeout: float = 10.0,
        opener: Callable[..., Any] = urllib.request.urlopen,
    ) -> None:
        self._token = token
        self._channel_id = channel_id
        self._timeout = timeout
        self._open = opener
        self._bot_id = bot_id_from_token(token)
        self._message_id: str | None = None

    def _request(self, method: str, path: str, body: object = None) -> tuple[Any, float]:
        data = None if body is None else json.dumps(body).encode()
        headers = {"Authorization": f"Bot {self._token}", "User-Agent": _USER_AGENT}
        if data is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(API + path, data=data, headers=headers, method=method)
        try:
            with self._open(request, timeout=self._timeout) as response:
                raw = response.read()
                now = _server_time(response.headers.get("Date"))
        except urllib.error.HTTPError as error:
            raise BoardError(_describe_http_error(error)) from error
        except (OSError, ValueError) as error:
            raise BoardError(
                t("no connection to Discord ({error})", error=getattr(error, "reason", error))
            ) from error
        try:
            return (json.loads(raw) if raw else None), now
        except ValueError as error:
            raise BoardError(t("Discord sent an unexpected response")) from error

    def _channel(self) -> int:
        if self._channel_id is not None:
            return self._channel_id
        app, _ = self._request("GET", "/applications/@me")
        owner = _owner_id(app)
        if owner is None:
            raise BoardError(t("could not find the owner of the bot"))
        channel, _ = self._request("POST", "/users/@me/channels", {"recipient_id": owner})
        if not isinstance(channel, dict) or "id" not in channel:
            raise BoardError(t("Discord did not open direct messages with the bot owner"))
        self._channel_id = int(channel["id"])
        return self._channel_id

    def _records(self, messages: object) -> list[tuple[int, str, Record]]:
        found: list[tuple[int, str, Record]] = []
        for message in messages if isinstance(messages, list) else []:
            if not isinstance(message, dict):
                continue
            author = message.get("author") or {}
            if self._bot_id is not None and str(author.get("id")) != str(self._bot_id):
                continue
            record = parse(str(message.get("content", "")))
            if record is not None:
                found.append((int(message["id"]), str(message["id"]), record))
        return found

    def _find(self, channel: int) -> tuple[str | None, Record, float]:
        # The service message is pinned, so it is found however busy the channel is.
        found: list[tuple[int, str, Record]] = []
        now = 0.0
        try:
            pins, now = self._request("GET", f"/channels/{channel}/pins")
            found = self._records(pins)
        except BoardError:
            pass  # no right to see pins: look through the history below
        if not found:
            # Not pinned (made by an older version, or pinning is not allowed here): look
            # further back than one page, or a busy channel hides it and a second one appears.
            before = ""
            for _ in range(FIND_PAGES):
                messages, now = self._request(
                    "GET", f"/channels/{channel}/messages?limit=100{before}"
                )
                if not isinstance(messages, list) or not messages:
                    break
                found += self._records(messages)
                oldest = min(int(message["id"]) for message in messages)
                before = f"&before={oldest}"
                if len(messages) < 100:
                    break
        if not found:
            return None, Record(), now
        # If two copies once created a message each, everybody uses the oldest one.
        _, message_id, record = min(found, key=lambda item: item[0])
        return message_id, record, now

    def _pin(self, channel: int, message_id: str) -> None:
        # Without the right to pin, the history search still finds the message.
        with contextlib.suppress(BoardError):
            self._request("PUT", f"/channels/{channel}/pins/{message_id}")

    def read(self) -> tuple[Record, float]:
        channel = self._channel()
        if self._message_id is not None:
            try:
                message, now = self._request(
                    "GET", f"/channels/{channel}/messages/{self._message_id}"
                )
            except BoardError:
                self._message_id = None  # deleted? look for it (or make a new one) below
            else:
                record = parse(str(message.get("content", ""))) if message else None
                if record is not None:
                    return record, now
                self._message_id = None
        message_id, record, now = self._find(channel)
        if message_id is None:
            message, now = self._request(
                "POST", f"/channels/{channel}/messages", {"content": render(Record())}
            )
            message_id = str(message["id"])
            self._pin(channel, message_id)
        self._message_id = message_id
        return record, now

    def write(self, record: Record) -> None:
        if self._message_id is None:
            self.read()
        channel = self._channel()
        self._request(
            "PATCH",
            f"/channels/{channel}/messages/{self._message_id}",
            {"content": render(record), "allowed_mentions": {"parse": []}},
        )


def _owner_id(app: object) -> str | None:
    if not isinstance(app, dict):
        return None
    team = app.get("team")
    if isinstance(team, dict) and team.get("owner_user_id"):
        return str(team["owner_user_id"])
    owner = app.get("owner")
    if isinstance(owner, dict) and owner.get("id"):
        return str(owner["id"])
    return None


def _server_time(header: str | None) -> float:
    if header:
        try:
            return parsedate_to_datetime(header).timestamp()
        except TypeError, ValueError:
            pass
    return time.time()


def _describe_http_error(error: urllib.error.HTTPError) -> str:
    code = None
    try:
        body = json.loads(error.read() or b"{}")
        code = body.get("code") if isinstance(body, dict) else None
    except OSError, ValueError:
        pass
    if error.code == 401:
        return t("Discord rejected the token")
    if code == 50007:
        return t(
            "the bot can't send direct messages to its owner: allow them in the "
            "server privacy settings or set HOSTING_CHANNEL_ID"
        )
    if error.code == 403:
        return t("the bot has no access to the channel for the service message")
    if error.code == 404:
        return t("the channel for the service message was not found")
    if error.code == 429:
        return t("Discord asks to wait: too many requests")
    return t("Discord returned error {code}", code=error.code)


ViewKind = Literal["free", "me", "other", "unavailable"]


@dataclass(frozen=True)
class View:
    """What the window shows about hosting."""

    kind: ViewKind
    host: str | None = None
    takeover_by: str | None = None  # someone asked the current host to let go
    detail: str = ""


class Coordinator:
    """The hosting rules for one copy of the program. Calls block: run them off the UI thread.

    `heartbeat` returns `View("me", takeover_by=...)` when someone asks to take the bot: the
    caller stops its bot and then calls `release`.
    """

    def __init__(
        self,
        board: Board,
        name: str,
        session: str,
        *,
        sleep: Callable[[float], object] | None = None,
        settle: float = CLAIM_SETTLE_SECONDS,
        stale_after: float = STALE_SECONDS,
    ) -> None:
        self.board = board
        self.name = clean_name(name)
        self.session = session
        self._cancelled = threading.Event()
        # By default a pause ends early when the program closes (see cancel).
        self._sleep = sleep if sleep is not None else self._cancelled.wait
        self._settle = settle
        self._stale_after = stale_after
        self._since = 0.0

    def _view(self, record: Record, now: float) -> View:
        if record.host is None or now - record.beat > self._stale_after:
            return View("free")
        kind: ViewKind = "me" if record.session == self.session else "other"
        return View(kind, record.host, record.takeover_name)

    def cancel(self) -> None:
        """The program is closing: a claim or a takeover under way gives up and cleans up.

        Without this, a takeover would go on in the background after the window has closed and
        claim the bot for a program that is gone: the host stops, and nobody plays.
        """
        self._cancelled.set()

    def _pause(self, seconds: float) -> bool:
        """Wait; True if the program is closing."""
        self._sleep(seconds)
        return self._cancelled.is_set()

    def _read(self) -> tuple[Record, float, View]:
        record, now = self.board.read()
        return record, now, self._view(record, now)

    def status(self) -> View:
        try:
            return self._read()[2]
        except BoardError as error:
            return View("unavailable", detail=str(error))

    def claim(self) -> View:
        """Become the host if nobody else is. Returns "me", "other" or "unavailable"."""
        try:
            _, now, view = self._read()
            if view.kind == "other":
                return view
            if self._cancelled.is_set():
                return View("free")
            self._since = now
            self.board.write(Record(self.name, self.session, since=now, beat=now))
            if self._pause(self._settle):
                self.release()  # nobody is going to play here
                return View("free")
            _, _, view = self._read()
        except BoardError as error:
            return View("unavailable", detail=str(error))
        return view if view.kind != "free" else View("other", detail=t("could not take the bot"))

    def heartbeat(self) -> View:
        """While hosting: refresh the heartbeat and report takeover requests."""
        try:
            record, now, view = self._read()
            if view.kind == "other":
                return view  # someone took over after deciding that we were gone
            if view.kind == "free" and record.host is not None and record.session != self.session:
                return view  # a stale claim of someone else: do not overwrite it blindly
            if record.takeover_session is not None and record.takeover_session != self.session:
                return View("me", self.name, record.takeover_name or t("someone"))
            self.board.write(Record(self.name, self.session, since=self._since or now, beat=now))
        except BoardError as error:
            return View("unavailable", detail=str(error))
        return View("me", self.name)

    def release(self) -> None:
        """Mark the bot free, if this copy is the host. Errors are ignored: it goes stale."""
        try:
            record, _ = self.board.read()
            if record.host is not None and record.session == self.session:
                self.board.write(Record())
        except BoardError:
            pass

    def _withdraw_takeover(self) -> None:
        """Take back our request to hand over the bot, if the host has not acted on it yet."""
        try:
            record, _ = self.board.read()
            if record.takeover_session == self.session:
                self.board.write(replace(record, takeover_name=None, takeover_session=None))
        except BoardError:
            pass

    def take_over(
        self,
        *,
        timeout: float = TAKEOVER_TIMEOUT,
        poll: float = TAKEOVER_POLL_SECONDS,
        clock: Callable[[], float] = time.monotonic,
    ) -> View:
        """Ask the host to let go, wait until it does (or goes stale), then claim."""
        try:
            record, _, view = self._read()
            if view.kind != "other":
                return self.claim()
            self.board.write(
                replace(record, takeover_name=self.name, takeover_session=self.session)
            )
            deadline = clock() + timeout
            while clock() < deadline:
                if self._pause(poll):
                    self._withdraw_takeover()
                    return View("free")
                record, _, view = self._read()
                if view.kind != "other":
                    return self.claim()
                if record.takeover_session is None:  # the host ignored it: ask again
                    self.board.write(
                        replace(record, takeover_name=self.name, takeover_session=self.session)
                    )
        except BoardError as error:
            return View("unavailable", detail=str(error))
        return View("other", view.host, detail=t("the host did not respond"))
