"""Hosting for the windows: runs the coordinator off the window's thread and keeps it fresh."""

import contextlib
import hashlib
import platform
import re
import uuid
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path
from typing import Protocol

from PySide6.QtCore import QObject, Qt, QTimer, Signal

from ..core.config import Settings
from ..core.i18n import t
from ..host.hosting import BEAT_SECONDS, Coordinator, DiscordBoard, View

# While someone else hosts, or nobody: how often to look who it is.
IDLE_POLL_SECONDS = 30.0


class CoordinatorLike(Protocol):
    name: str

    def status(self) -> View: ...
    def claim(self) -> View: ...
    def heartbeat(self) -> View: ...
    def release(self) -> None: ...
    def take_over(self) -> View: ...


CoordinatorFactory = Callable[[Settings, str], CoordinatorLike]


SESSION_FILE = "hosting-session"
_SESSION_RE = re.compile(r"([0-9a-f]{12}) ([0-9a-f]{12})")


def new_session() -> str:
    return uuid.uuid4().hex[:12]


def machine_id() -> str:
    """Tells this computer apart from others: the computer name and the network card."""
    text = f"{platform.node()}|{uuid.getnode()}"
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def saved_session(folder: Path) -> str:
    """This copy's hosting session, the same after a restart.

    After a crash, the service message still names this computer as the host for a while.
    With a fresh session every start, the program would take its own old record for someone
    else's and refuse to start (or wait for it to go stale). Only one window runs per folder
    (window.lock). The file also names the computer: a folder copied to another computer
    (by hand, or synced by OneDrive) must not share the session, or both computers would take
    each other's record for their own and could both start the bot.
    """
    path = folder / SESSION_FILE
    here = machine_id()
    with contextlib.suppress(OSError, UnicodeError):
        match = _SESSION_RE.fullmatch(path.read_text(encoding="ascii").strip())
        if match is not None and match[2] == here:
            return match[1]
    session = new_session()
    with contextlib.suppress(OSError):
        folder.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{session} {here}\n", encoding="ascii")
    return session


def discord_coordinator(settings: Settings, session: str) -> CoordinatorLike:
    assert settings.discord_token is not None
    board = DiscordBoard(
        settings.discord_token.get_secret_value(), channel_id=settings.hosting_channel_id
    )
    return Coordinator(board, settings.display_host_name, session)


def describe(view: View | None) -> str:
    """One line about who hosts, for people."""
    if view is None:
        return t("Checking whether someone else hosts the bot…")
    match view.kind:
        case "me":
            return t("This computer hosts the bot.")
        case "other":
            return t("The bot is hosted by {value} now.", value=view.host or t("someone else"))
        case "free":
            return t("Nobody is hosting the bot right now.")
        case "unavailable":
            return t(
                "Could not find out whether someone else hosts the bot: {detail}.",
                detail=view.detail,
            )


class HostingWatch(QObject):
    """Keeps an eye on who hosts the bot; while this computer hosts, keeps its heartbeat.

    `takeover_requested(name)` means that the window must stop its bot: someone took it over.
    After the bot has stopped, the window calls `release`.
    """

    view_changed = Signal(object)
    takeover_requested = Signal(str)
    _deliver = Signal(object)

    def __init__(
        self,
        coordinator: CoordinatorLike,
        parent: QObject | None = None,
        *,
        beat_seconds: float = BEAT_SECONDS,
        idle_seconds: float = IDLE_POLL_SECONDS,
    ) -> None:
        super().__init__(parent)
        self.coordinator = coordinator
        self.view: View | None = None
        self.hosting = False
        self._handing_over = False
        self._claiming = False  # a claim or a takeover is under way
        self._closed = False
        self._beat_ms = int(beat_seconds * 1000)
        self._idle_ms = int(idle_seconds * 1000)
        self._pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="hosting")
        # Always queued: a result can be ready before the call that asked for it has returned.
        self._deliver.connect(lambda function: function(), Qt.ConnectionType.QueuedConnection)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refresh)
        self._timer.start(self._idle_ms)

    def _submit[T](self, work: Callable[[], T], done: Callable[[T], None]) -> Future[T] | None:
        def finished(future: Future[T]) -> None:
            if future.cancelled() or self._closed:
                return
            try:
                result = future.result()
            except Exception as error:  # a bug, not a network problem: show it, keep going
                failed = View("unavailable", detail=t("internal error: {error}", error=error))
                self._deliver.emit(lambda: self._apply(failed))
                return
            self._deliver.emit(lambda: done(result))

        try:
            future = self._pool.submit(work)
        except RuntimeError:  # shut down
            return None
        future.add_done_callback(finished)
        return future

    def _apply(self, view: View) -> None:
        if view.kind == "me" and not self.hosting and not self._claiming:
            # Our own record, left by a run of this program that ended without letting go
            # (a crash, a killed process, a power cut): nobody plays here, so free the bot.
            self._submit(self.coordinator.release, lambda _: self.refresh())
            view = View("free")
        self.view = view
        if self.hosting and not self._handing_over:
            taker = view.takeover_by if view.kind == "me" else view.host
            if view.kind == "other" or (view.kind == "me" and view.takeover_by):
                self._handing_over = True
                self.takeover_requested.emit(taker or t("someone"))
        self.view_changed.emit(view)

    def refresh(self) -> None:
        work = self.coordinator.heartbeat if self.hosting else self.coordinator.status
        self._submit(work, self._apply)

    def set_hosting(self, hosting: bool) -> None:
        self.hosting = hosting
        self._handing_over = False
        self._timer.start(self._beat_ms if hosting else self._idle_ms)

    def claim(self, done: Callable[[View], None]) -> None:
        def finished(view: View) -> None:
            self._claiming = False
            if view.kind in ("me", "unavailable"):
                self.set_hosting(True)
            self._apply(view)
            done(view)

        self._claiming = True
        self._submit(self.coordinator.claim, finished)

    def take_over(self, done: Callable[[View], None]) -> None:
        def finished(view: View) -> None:
            self._claiming = False
            if view.kind in ("me", "unavailable"):
                self.set_hosting(True)
            self._apply(view)
            done(view)

        self._claiming = True
        self._submit(self.coordinator.take_over, finished)

    def release(self, then: Callable[[], None] | None = None) -> None:
        """The bot has stopped: let the others have it. `then` runs once that has gone through
        (at once if there was nothing to release), so the watch can be replaced safely."""

        def finished(_: None) -> None:
            self.refresh()
            if then is not None:
                then()

        if not self.hosting:
            if then is not None:
                then()
            return
        self.set_hosting(False)
        self._submit(self.coordinator.release, finished)

    def release_now(self, timeout: float = 5.0) -> None:
        """Release before the program closes, waiting a little for it to get through."""
        if not self.hosting:
            return
        self.hosting = False
        future = self._submit(self.coordinator.release, lambda _: None)
        if future is not None:
            # If it does not get through, the heartbeat goes stale and the bot becomes free.
            with contextlib.suppress(Exception):
                future.result(timeout)

    def shutdown(self) -> None:
        """Stop for good. A claim or a takeover under way gives up, so it never takes the bot
        for a window that is gone (the program would also linger until it ended)."""
        self._closed = True
        self._timer.stop()
        cancel = getattr(self.coordinator, "cancel", None)
        if callable(cancel):
            cancel()
        self._pool.shutdown(wait=False, cancel_futures=True)
