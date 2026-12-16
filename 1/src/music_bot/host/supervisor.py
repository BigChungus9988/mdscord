"""Keeping the bot alive: yt-dlp updates and the restart-after-a-crash loop."""

import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable
from pathlib import Path

from ..core.i18n import t
from .control import (
    ALREADY_RUNNING_TEXT,
    EXIT_ALREADY_RUNNING,
    EXIT_CONFIG_ERROR,
    EXIT_LOGIN_FAILED,
    EXIT_OK,
    EXIT_RESTART,
)

log = logging.getLogger("music_bot.launcher")

# YouTube changes often, and most breakages are fixed by a fresh yt-dlp.
UPDATE_PACKAGES = ("yt-dlp", "yt-dlp-ejs", "deno")
# Do not look for updates more often than this, however often the bot restarts.
UPDATE_MIN_INTERVAL = 60 * 60.0
# Pauses before restarting a crashed bot: longer and longer while it keeps crashing.
RESTART_DELAYS = (15.0, 30.0, 60.0, 120.0, 300.0)
# A run at least this long counts as healthy and resets the pause.
STABLE_RUN_SECONDS = 60.0

_FATAL_EXITS = {
    EXIT_CONFIG_ERROR: (
        "The bot did not start: the token is not set or the .env file has an error."
    ),
    EXIT_LOGIN_FAILED: "The bot did not start: Discord rejected the token.",
    EXIT_ALREADY_RUNNING: ALREADY_RUNNING_TEXT,
}
_INSTALLED_RE = re.compile(r"^\s*\+\s*([A-Za-z0-9_.-]+)==(\S+)", re.MULTILINE)

# Keeps console windows from popping up when a windowless program starts a console one.
NO_WINDOW = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0


def find_uv(root: Path) -> str | None:
    candidates = (
        os.environ.get("MUSIC_BOT_UV"),  # set by MusicBot.exe
        str(root / ".tools" / "uv.exe"),  # where MusicBot.exe puts its own copy
        os.environ.get("UV"),  # set by `uv run`
        shutil.which("uv"),
        str(Path.home() / ".local" / "bin" / "uv.exe"),
    )
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return candidate
    return None


# How long one "uv sync" may take before it is given up.
UPDATE_TIMEOUT = 600.0
# uv runs that were left to finish on their own because the bot was stopped meanwhile.
_left_running: list[subprocess.Popen[bytes]] = []


def _run_uv(command: list[str], root: Path, stop: threading.Event | None) -> tuple[int | None, str]:
    """Run uv; None instead of the exit code when the bot was stopped meanwhile.

    Then uv is left to finish by itself: killing it halfway could leave a library half
    installed. Its output goes to a file rather than a pipe, so nobody has to read it.
    """
    with tempfile.TemporaryFile() as output:
        process = subprocess.Popen(
            command,
            cwd=root,
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=output,
            creationflags=NO_WINDOW,
        )
        deadline = time.monotonic() + UPDATE_TIMEOUT
        while True:
            try:
                code = process.wait(timeout=0.2)
                break
            except subprocess.TimeoutExpired:
                if stop is not None and stop.is_set():
                    _left_running[:] = [p for p in _left_running if p.poll() is None]
                    _left_running.append(process)
                    return None, ""
                if time.monotonic() > deadline:
                    process.kill()
                    process.wait()
                    raise subprocess.TimeoutExpired(command, UPDATE_TIMEOUT) from None
        output.seek(0)
        return code, output.read().decode("utf-8", errors="replace")


def update_packages(root: Path, stop: threading.Event | None = None) -> bool:
    """Upgrade yt-dlp and its helpers with uv; False if that was not possible.

    `stop` set by the window (Stop or Quit) ends the wait at once.
    """
    uv = find_uv(root)
    if uv is None:
        log.warning(
            t("uv was not found, so yt-dlp can't be updated. Start the bot with MusicBot.exe.")
        )
        return False

    log.info(t("Checking for yt-dlp updates..."))
    command = [uv, "sync", "--no-dev", "--inexact"]
    for package in UPDATE_PACKAGES:
        command += ["--upgrade-package", package]
    error = ""
    for attempt in (1, 2):
        try:
            code, output = _run_uv(command, root, stop)
        except (OSError, subprocess.TimeoutExpired) as e:
            error = str(e)
        else:
            if code is None:
                return False  # stopping: the update finishes in the background
            if code == 0:
                upgraded = [
                    f"{name} {version}"
                    for name, version in _INSTALLED_RE.findall(output)
                    if name.lower() in UPDATE_PACKAGES
                ]
                if upgraded:
                    log.info(t("Updated: %s."), ", ".join(upgraded))
                else:
                    log.info(t("No updates."))
                return True
            error = output.strip()
        if attempt == 1:
            # An antivirus can briefly lock freshly unpacked files.
            if stop is not None:
                if stop.wait(5):
                    return False
            else:
                time.sleep(5)

    reason = error.splitlines()[-1] if error else t("unknown error")
    log.warning(t("Could not check for updates (no internet?): %s"), reason)
    log.warning(t("Starting the bot with the versions already installed."))
    return False


def supervise_loop(
    *,
    run_bot: Callable[[], int],
    update: Callable[[], object],
    wait: Callable[[float], bool],
    clock: Callable[[], float] = time.monotonic,
) -> int:
    """Run the bot again and again until it stops for a reason that a restart cannot fix.

    `wait(seconds)` sleeps and returns True if the user asked to stop in the meantime.
    """
    failures = 0
    last_update: float | None = None
    while True:
        if last_update is None or clock() - last_update >= UPDATE_MIN_INTERVAL:
            update()
            last_update = clock()
        if wait(0):
            log.info(t("Bot stopped."))
            return EXIT_OK

        log.info(t("Starting the bot..."))
        started = clock()
        code = run_bot()
        if code == EXIT_OK:
            log.info(t("Bot stopped."))
            return EXIT_OK
        if code in _FATAL_EXITS:
            log.error(t(_FATAL_EXITS[code]))
            return code
        if code == EXIT_RESTART:
            log.info(t("Restarting the bot to update yt-dlp."))
            failures = 0
            last_update = None
            continue
        if wait(0):  # the bot was killed because it did not stop in time
            log.info(t("Bot stopped."))
            return EXIT_OK

        if clock() - started >= STABLE_RUN_SECONDS:
            failures = 0
        delay = RESTART_DELAYS[min(failures, len(RESTART_DELAYS) - 1)]
        failures += 1
        log.warning(t("The bot exited with an error (code %s). Restarting in %d s."), code, delay)
        if wait(delay):
            log.info(t("Bot stopped."))
            return EXIT_OK
