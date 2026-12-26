"""Runs the bot for the control window: a background thread that owns the bot process."""

import enum
import logging
import os
import re
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Literal

from ..core.config import Settings
from ..core.i18n import t
from .control import (
    ALREADY_RUNNING_TEXT,
    EXIT_ALREADY_RUNNING,
    EXIT_CONFIG_ERROR,
    EXIT_LOGIN_FAILED,
    EXIT_OK,
    EXIT_RESTART,
    SUPERVISED_ENV,
    Control,
    InstanceLock,
)
from .supervisor import NO_WINDOW, supervise_loop, update_packages
from .winjob import kill_with_parent

log = logging.getLogger("music_bot.launcher")

# How long the bot gets to leave voice channels and log out before it is killed.
STOP_GRACE_SECONDS = 10.0

# "[2026-11-14 20:32:02] [INFO    ] music_bot.bot: Logged in as DJ#1234, servers: 2"
_LOG_LINE_RE = re.compile(r"\[[^\]]+\] \[(?P<level>[A-Z]+)\s*\] (?P<name>[^:]+): (?P<message>.*)")
_ONLINE_RE = re.compile(r"Logged in as (?P<name>.+), servers: (?P<guilds>\d+)")
_EXPECTED_EXITS = frozenset(
    {EXIT_OK, EXIT_CONFIG_ERROR, EXIT_LOGIN_FAILED, EXIT_ALREADY_RUNNING, EXIT_RESTART}
)
# The last line of a crash traceback, in words a person can act on.
_CRASH_HINTS: tuple[tuple[str, str], ...] = (
    ("Cannot connect to host", "no connection to Discord. Check the internet."),
    ("getaddrinfo failed", "no connection to Discord. Check the internet."),
    ("Temporary failure in name resolution", "no connection to Discord. Check the internet."),
)

Severity = Literal["info", "warning", "error"]


class Phase(enum.Enum):
    UPDATING = "updating"  # looking for a fresh yt-dlp
    CONNECTING = "connecting"  # the bot process is starting and logging in
    WAITING = "waiting"  # the bot crashed; pausing before the next attempt
    STOPPING = "stopping"


@dataclass(frozen=True)
class PhaseChanged:
    phase: Phase
    seconds: int = 0  # for WAITING: how long the pause is


@dataclass(frozen=True)
class Online:
    bot_name: str
    guilds: int


@dataclass(frozen=True)
class LogLine:
    text: str
    severity: Severity = "info"


@dataclass(frozen=True)
class Finished:
    exit_code: int


Event = PhaseChanged | Online | LogLine | Finished


def bot_command() -> list[str]:
    """The command that starts the bot process."""
    python = Path(sys.executable)
    if python.name.lower() == "pythonw.exe":
        # The window runs under pythonw, which has no output streams; the bot needs them.
        python = python.with_name("python.exe")
    return [str(python), "-m", "music_bot", "bot"]


def spawn_bot_process(root: Path) -> subprocess.Popen[str]:
    """Start the bot hidden, with its output piped to us."""
    env = {**os.environ, SUPERVISED_ENV: "1", "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1"}
    process = subprocess.Popen(
        bot_command(),
        cwd=root,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
        creationflags=NO_WINDOW,
    )
    kill_with_parent(process)
    return process


def describe_crash(last_line: str) -> str:
    for needle, text in _CRASH_HINTS:
        if needle in last_line:
            return t("Reason: {text}", text=t(text))
    return t("Reason: {last_line}", last_line=last_line)


class _ForwardHandler(logging.Handler):
    """Sends the launcher's log messages to the window."""

    def __init__(self, sink: Callable[[Event], None]) -> None:
        super().__init__()
        self._sink = sink

    def emit(self, record: logging.LogRecord) -> None:
        severity: Severity = (
            "error"
            if record.levelno >= logging.ERROR
            else "warning"
            if record.levelno >= logging.WARNING
            else "info"
        )
        self._sink(LogLine(record.getMessage(), severity))


class BotRunner:
    """Starts, watches, restarts and stops the bot process.

    Everything that happens is reported through `emit`, which is called from a background
    thread: the receiver must hand the event over to its own thread.
    """

    def __init__(
        self,
        root: Path,
        emit: Callable[[Event], None],
        *,
        spawn: Callable[[Path], subprocess.Popen[str]] = spawn_bot_process,
        update: Callable[[Path, threading.Event], object] = update_packages,
    ) -> None:
        self._root = root
        self._emit = emit
        self._spawn = spawn
        self._update_packages = update
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._process: subprocess.Popen[str] | None = None
        self._control: Control | None = None

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    @property
    def stopping(self) -> bool:
        return self.running and self._stop.is_set()

    def start(self, settings: Settings) -> None:
        if self.running:
            return
        self._stop.clear()
        self._control = Control(settings.log_dir)
        self._thread = threading.Thread(
            target=self._run, args=(settings, self._control), name="bot-runner", daemon=True
        )
        self._thread.start()

    def stop(self) -> None:
        """Ask the bot to stop; it is killed if it does not manage in time."""
        if not self.running or self._stop.is_set():
            return
        self._stop.set()
        self._emit(PhaseChanged(Phase.STOPPING))
        if self._control is not None:
            self._control.stop.send()
        threading.Thread(target=self._kill_if_stuck, name="bot-stop-watchdog", daemon=True).start()

    def wait(self, timeout: float | None = None) -> bool:
        """Wait until the runner has finished; True if it has."""
        if self._thread is not None:
            self._thread.join(timeout)
        return not self.running

    def _kill_if_stuck(self) -> None:
        deadline = time.monotonic() + STOP_GRACE_SECONDS
        while time.monotonic() < deadline:
            if not self.running:
                return
            time.sleep(0.1)
        process = self._process
        if process is not None and process.poll() is None:
            log.warning(t("The bot did not stop in time, terminating it."))
            process.kill()

    def _run(self, settings: Settings, control: Control) -> None:
        lock = InstanceLock(control.lock_path)
        if not lock.acquire():
            self._emit(LogLine(t(ALREADY_RUNNING_TEXT), "error"))
            self._emit(Finished(EXIT_ALREADY_RUNNING))
            return

        handlers = self._attach_logging(settings.log_dir)
        code = 1
        try:
            control.stop.consume()  # a leftover from an earlier session
            code = supervise_loop(run_bot=self._run_bot, update=self._update, wait=self._wait)
        except Exception:
            log.exception(t("Internal error while starting the bot"))
        finally:
            control.stop.consume()
            for handler in handlers:
                log.removeHandler(handler)
                handler.close()
            lock.release()
            self._emit(Finished(code))

    def _attach_logging(self, log_dir: Path) -> list[logging.Handler]:
        log_dir.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(
            log_dir / "launcher.log", maxBytes=1024 * 1024, backupCount=1, encoding="utf-8"
        )
        file_handler.setFormatter(
            logging.Formatter(
                "[{asctime}] [{levelname:<8}] {message}", "%Y-%m-%d %H:%M:%S", style="{"
            )
        )
        handlers: list[logging.Handler] = [file_handler, _ForwardHandler(self._emit)]
        log.setLevel(logging.INFO)
        log.propagate = False
        for handler in handlers:
            log.addHandler(handler)
        return handlers

    def _update(self) -> None:
        self._emit(PhaseChanged(Phase.UPDATING))
        self._update_packages(self._root, self._stop)  # Stop and Quit end the wait

    def _wait(self, seconds: float) -> bool:
        if seconds > 0:
            self._emit(PhaseChanged(Phase.WAITING, seconds=int(seconds)))
        return self._stop.wait(seconds)

    def _run_bot(self) -> int:
        self._emit(PhaseChanged(Phase.CONNECTING))
        process = self._spawn(self._root)
        self._process = process
        last_plain_line = ""
        try:
            assert process.stdout is not None
            for raw in process.stdout:
                line = raw.rstrip("\r\n")
                if not self._handle_log_line(line) and line.strip():
                    last_plain_line = line.strip()  # e.g. the end of a crash traceback
            code = process.wait()
        finally:
            self._process = None
        if code not in _EXPECTED_EXITS and last_plain_line and not self._stop.is_set():
            self._emit(LogLine(describe_crash(last_plain_line), "error"))
        return code

    def _handle_log_line(self, line: str) -> bool:
        """Report what matters from a line of the bot's log; False if it is not a log line."""
        match = _LOG_LINE_RE.fullmatch(line)
        if match is None:
            return False
        message = match["message"]
        if online := _ONLINE_RE.fullmatch(message):
            self._emit(Online(online["name"], int(online["guilds"])))
        elif match["level"] in ("ERROR", "CRITICAL"):
            self._emit(LogLine(message, "error"))
        elif match["level"] == "WARNING":
            self._emit(LogLine(message, "warning"))
        return True
