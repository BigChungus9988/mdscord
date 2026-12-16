"""Which version of the code runs here, when it came, and whether GitHub has a newer one.

The client MusicBot.exe writes the commit it installed into `.commit` next to the code; the
file's time is when that update was installed. A folder unpacked by hand has no `.commit`:
then the time of pyproject.toml stands for when the code came.
"""

import contextlib
import ctypes
import os
import sys
import tomllib
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .i18n import t

COMMIT_FILE = ".commit"
# Where the window keeps the path of the MusicBot.exe that started it (see remember_launcher).
LAUNCHER_FILE = "launcher-path.txt"
_USER_AGENT = "MusicBot-window"
_SHORT = 7


@dataclass(frozen=True)
class Installed:
    version: str
    commit: str | None  # the full commit, for the client exe only
    updated_at: datetime | None

    @property
    def short_commit(self) -> str | None:
        return self.commit[:_SHORT] if self.commit else None

    def describe(self) -> str:
        """For the window: "Version 0.2.0 · 1a2b3c4 · updated 14.12.2026 18:30"."""
        parts = [t("Version {value}", value=self.version)]
        if self.short_commit:
            parts.append(self.short_commit)
        if self.updated_at is not None:
            parts.append(t("updated {value}", value=self.updated_at.strftime("%d.%m.%Y %H:%M")))
        return " · ".join(parts)

    def log_line(self) -> str:
        """For the logs, always in English."""
        line = f"Music Bot {self.version}"
        if self.commit:
            line += f", commit {self.commit}"
        if self.updated_at is not None:
            line += f", code from {self.updated_at:%Y-%m-%d %H:%M}"
        return line


def installed(root: Path) -> Installed:
    version = "?"
    with contextlib.suppress(OSError, tomllib.TOMLDecodeError, KeyError, TypeError):
        data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
        version = str(data["project"]["version"])
    commit: str | None = None
    updated_at: datetime | None = None
    marker = root / COMMIT_FILE
    with contextlib.suppress(OSError):
        text = marker.read_text(encoding="utf-8-sig").strip().lower()
        if len(text) == 40 and all(c in "0123456789abcdef" for c in text):
            commit = text
            updated_at = datetime.fromtimestamp(marker.stat().st_mtime)
    if updated_at is None:
        with contextlib.suppress(OSError):
            updated_at = datetime.fromtimestamp((root / "pyproject.toml").stat().st_mtime)
    return Installed(version, commit, updated_at)


def latest_commit(repo: str, branch: str, timeout: float = 10.0) -> str:
    """The newest commit of the branch on GitHub (the same question MusicBot.exe asks)."""
    request = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/commits/{branch}",
        headers={"User-Agent": _USER_AGENT, "Accept": "application/vnd.github.sha"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        sha = response.read(200).decode("ascii", errors="replace").strip().lower()
    if len(sha) != 40:
        raise ValueError(t("GitHub sent an unexpected answer."))
    return sha


def describe_check_error(error: Exception) -> str:
    if isinstance(error, urllib.error.HTTPError):
        if error.code == 404:
            return t("GitHub can't find the repository or the branch.")
        return t("GitHub returned error {code}.", code=error.code)
    reason = getattr(error, "reason", error)
    return t("Could not reach GitHub ({error}).", error=reason)


def last_update_problem(log_dir: Path) -> str | None:
    """What went wrong in the last update by MusicBot.exe, from setup.log; None if nothing."""
    try:
        text = (log_dir / "setup.log").read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return None
    # Each start of MusicBot.exe adds a block that opens with "[yyyy-mm-dd hh:mm:ss]".
    blocks = [block for block in text.split("\n[") if block.strip()]
    if not blocks:
        return None
    for line in blocks[-1].splitlines():
        if line.startswith(("Update check failed", "Update download failed", "Update install")):
            return line.strip()
    return None


# ----- the MusicBot.exe that started the window -----


def _parent_pid(pid: int) -> int | None:
    """The parent of a process, from the Windows process list."""

    class Entry(ctypes.Structure):
        _fields_ = (
            ("dwSize", ctypes.c_uint32),
            ("cntUsage", ctypes.c_uint32),
            ("th32ProcessID", ctypes.c_uint32),
            ("th32DefaultHeapID", ctypes.c_size_t),
            ("th32ModuleID", ctypes.c_uint32),
            ("cntThreads", ctypes.c_uint32),
            ("th32ParentProcessID", ctypes.c_uint32),
            ("pcPriClassBase", ctypes.c_long),
            ("dwFlags", ctypes.c_uint32),
            ("szExeFile", ctypes.c_wchar * 260),
        )

    kernel32 = ctypes.windll.kernel32
    kernel32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    snapshot = kernel32.CreateToolhelp32Snapshot(0x2, 0)  # TH32CS_SNAPPROCESS
    if not snapshot or snapshot == ctypes.c_void_p(-1).value:
        return None
    try:
        entry = Entry()
        entry.dwSize = ctypes.sizeof(Entry)
        found = kernel32.Process32FirstW(ctypes.c_void_p(snapshot), ctypes.byref(entry))
        while found:
            if entry.th32ProcessID == pid:
                return int(entry.th32ParentProcessID)
            found = kernel32.Process32NextW(ctypes.c_void_p(snapshot), ctypes.byref(entry))
    finally:
        kernel32.CloseHandle(ctypes.c_void_p(snapshot))
    return None


def _image_path(pid: int) -> Path | None:
    kernel32 = ctypes.windll.kernel32
    kernel32.OpenProcess.restype = ctypes.c_void_p
    handle = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return None
    try:
        size = ctypes.c_uint32(32768)
        buffer = ctypes.create_unicode_buffer(size.value)
        if not kernel32.QueryFullProcessImageNameW(
            ctypes.c_void_p(handle), 0, buffer, ctypes.byref(size)
        ):
            return None
        return Path(buffer.value)
    finally:
        kernel32.CloseHandle(ctypes.c_void_p(handle))


def _is_launcher(path: Path) -> bool:
    """A client MusicBot.exe: an .exe with the payload at its end."""
    from ..host import client_exe

    try:
        return path.suffix.lower() == ".exe" and client_exe.read_payload(path) is not None
    except OSError:
        return False


def find_launcher() -> Path | None:
    """The client MusicBot.exe among the ancestors of this process, if it is still running.

    The window is started as MusicBot.exe → .venv pythonw.exe → Python, and MusicBot.exe
    waits a few seconds before it exits: ask right at the start.
    """
    if sys.platform != "win32":
        return None
    pid: int | None = os.getpid()
    with contextlib.suppress(AttributeError, OSError):
        for _ in range(4):
            pid = _parent_pid(pid) if pid else None
            if not pid:
                return None
            path = _image_path(pid)
            if path is None:
                return None
            if path.name.lower().startswith("python"):
                continue  # the .venv launcher of Python
            return path if _is_launcher(path) else None
    return None


def remember_launcher(log_dir: Path, found: Path | None) -> None:
    if found is None:
        return
    with contextlib.suppress(OSError):
        log_dir.mkdir(parents=True, exist_ok=True)
        (log_dir / LAUNCHER_FILE).write_text(str(found), encoding="utf-8")


def remembered_launcher(log_dir: Path) -> Path | None:
    """The MusicBot.exe to run for an update, if it is still where it was."""
    try:
        path = Path((log_dir / LAUNCHER_FILE).read_text(encoding="utf-8").strip())
    except OSError:
        return None
    return path if path.is_file() and _is_launcher(path) else None
