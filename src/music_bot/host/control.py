"""What the control window and the bot process share: exit codes, locks and small requests."""

import contextlib
import sys
from pathlib import Path
from typing import IO

EXIT_OK = 0
EXIT_CONFIG_ERROR = 2  # no token or a broken .env: restarting will not help
EXIT_LOGIN_FAILED = 3  # Discord rejected the token: restarting will not help
EXIT_ALREADY_RUNNING = 4
EXIT_RESTART = 10  # the bot asks to be restarted right away (to update yt-dlp)

# Set for the bot process started by the control window, which already holds the lock.
SUPERVISED_ENV = "MUSIC_BOT_SUPERVISED"

NO_TOKEN_TEXT = "The bot token is not set. Open Music Bot and enter the token on the Settings page."
ALREADY_RUNNING_TEXT = "The bot is already running in another window or program."

if sys.platform == "win32":
    import msvcrt

    def _lock(file: IO[bytes]) -> None:
        file.seek(0)
        msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)

    def _unlock(file: IO[bytes]) -> None:
        file.seek(0)
        msvcrt.locking(file.fileno(), msvcrt.LK_UNLCK, 1)

else:
    import fcntl

    def _lock(file: IO[bytes]) -> None:
        fcntl.flock(file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

    def _unlock(file: IO[bytes]) -> None:
        fcntl.flock(file.fileno(), fcntl.LOCK_UN)


class InstanceLock:
    """A lock file that lets only one process at a time do something in this folder.

    The operating system drops the lock when the process dies, so it never gets stale.
    """

    def __init__(self, path: Path) -> None:
        self.path = path
        self._file: IO[bytes] | None = None

    @property
    def held(self) -> bool:
        return self._file is not None

    def acquire(self) -> bool:
        if self._file is not None:
            return True
        self.path.parent.mkdir(parents=True, exist_ok=True)
        file = self.path.open("a+b")
        try:
            _lock(file)
        except OSError:
            file.close()
            return False
        self._file = file
        return True

    def release(self) -> None:
        if self._file is None:
            return
        with contextlib.suppress(OSError):
            _unlock(self._file)
        self._file.close()
        self._file = None


class Request:
    """A one-shot message between processes: a file that exists until someone consumes it."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def send(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.touch()

    def consume(self) -> bool:
        """True if the request was pending; it is removed."""
        try:
            self.path.unlink()
        except OSError:  # most of the time: there is no request
            return False
        return True


class Control:
    """The files in the runtime folder through which the window and the bot coordinate."""

    def __init__(self, runtime_dir: Path) -> None:
        self.runtime_dir = runtime_dir
        # Held while the bot runs: only one copy of the bot per folder.
        self.lock_path = runtime_dir / "bot.lock"
        # Held while the control window is open: only one window per folder.
        self.window_lock_path = runtime_dir / "window.lock"
        # The window asks the bot to shut down gracefully.
        self.stop = Request(runtime_dir / "stop.request")
        # A second launch asks the window that is already open to come to the front.
        self.show_window = Request(runtime_dir / "show.request")

    def is_running(self) -> bool:
        if not self.lock_path.exists():
            return False
        probe = InstanceLock(self.lock_path)
        if probe.acquire():
            probe.release()
            return False
        return True
