"""Windows desktop integration: shortcuts, Explorer, the taskbar identity of the window."""

import contextlib
import ctypes
import os
import subprocess
from ctypes import wintypes
from pathlib import Path

from PySide6.QtCore import QFile, QStandardPaths

from .i18n import t

APP_NAME = "Music Bot"
LAUNCHER_NAME = "MusicBot.exe"
# Makes Windows show the window under its own taskbar icon instead of Python's.
_APP_USER_MODEL_ID = "MusicBot.ControlWindow"


def set_taskbar_identity() -> None:
    # If this fails (not Windows, or a very old one), only the taskbar icon is affected.
    with contextlib.suppress(AttributeError, OSError):
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(_APP_USER_MODEL_ID)


def use_dark_title_bar(window_handle: int, dark: bool = True) -> None:
    """Ask Windows to draw the title bar of the window dark or light, to match its contents."""
    try:
        value = ctypes.c_int(1 if dark else 0)
        # DWMWA_USE_IMMERSIVE_DARK_MODE is 20 on current Windows and was 19 on early Windows 10.
        for attribute in (20, 19):
            result = ctypes.windll.dwmapi.DwmSetWindowAttribute(
                wintypes.HWND(window_handle), attribute, ctypes.byref(value), ctypes.sizeof(value)
            )
            if result == 0:
                return
    except AttributeError, OSError:
        pass  # purely cosmetic


def start_detached(program: Path) -> None:
    """Start a program that outlives this one (MusicBot.exe after "Update and restart")."""
    flags = 0
    if os.name == "nt":
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    with contextlib.suppress(OSError):
        subprocess.Popen([str(program)], cwd=program.parent, creationflags=flags, close_fds=True)


def open_folder(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    os.startfile(path)


def reveal_file(path: Path) -> None:
    """Open Explorer with the file selected."""
    subprocess.Popen(["explorer", f"/select,{path}"])


def desktop_folder() -> Path:
    """The user's desktop, wherever Windows keeps it (it can live in OneDrive)."""
    location = QStandardPaths.StandardLocation.DesktopLocation
    return Path(QStandardPaths.writableLocation(location))


def create_shortcut(target: Path, *, folder: Path | None = None, name: str = APP_NAME) -> Path:
    """Create a shortcut to the program, on the desktop unless a folder is given.

    The shortcut takes its icon from the program and starts it in the program's folder.
    """
    if not target.is_file():
        raise FileNotFoundError(t("file not found: {target}", target=target))
    link = (folder or desktop_folder()) / f"{name}.lnk"
    link.unlink(missing_ok=True)  # Qt does not overwrite an existing shortcut
    # Qt writes the shortcut through the Unicode shell interface, so any characters in the
    # paths work (the WScript.Shell way breaks on letters outside the system code page).
    if not QFile.link(str(target), str(link)):
        raise OSError(t("Windows did not allow creating the shortcut {link}", link=link))
    return link
