"""Control the music without opening the window: the tray menu and the keyboard's media keys."""

import ctypes
import logging
import sys
from collections.abc import Callable
from typing import Any, Protocol

from PySide6.QtCore import QObject
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMenu

from ..core.i18n import t
from ..host.remote import Action
from .playback import PlaybackPanel

log = logging.getLogger(__name__)

WM_HOTKEY = 0x0312
_MOD_NOREPEAT = 0x4000
# Windows virtual-key codes of the media keys, and what each one does.
MEDIA_KEYS: dict[int, Action] = {
    0xB3: "toggle_pause",  # VK_MEDIA_PLAY_PAUSE
    0xB0: "next",  # VK_MEDIA_NEXT_TRACK
    0xB1: "previous",  # VK_MEDIA_PREV_TRACK
}
_FIRST_ID = 0xB0A0  # hotkey ids, one per key


class Hotkeys(Protocol):
    def register(self, window: int, key_id: int, key: int) -> bool: ...
    def unregister(self, window: int, key_id: int) -> None: ...


class WindowsHotkeys:
    """RegisterHotKey: Windows sends the key to our window, wherever the focus is."""

    def __init__(self) -> None:
        win_dll = getattr(ctypes, "WinDLL")  # noqa: B009 - only exists on Windows
        self._user32 = win_dll("user32", use_last_error=True)
        self._user32.RegisterHotKey.argtypes = (
            ctypes.c_void_p,
            ctypes.c_int,
            ctypes.c_uint,
            ctypes.c_uint,
        )
        self._user32.RegisterHotKey.restype = ctypes.c_int
        self._user32.UnregisterHotKey.argtypes = (ctypes.c_void_p, ctypes.c_int)
        self._user32.UnregisterHotKey.restype = ctypes.c_int

    def register(self, window: int, key_id: int, key: int) -> bool:
        return bool(self._user32.RegisterHotKey(window, key_id, _MOD_NOREPEAT, key))

    def unregister(self, window: int, key_id: int) -> None:
        self._user32.UnregisterHotKey(window, key_id)


def _short(text: str, limit: int = 60) -> str:
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def hotkey_id(message: int) -> int | None:
    """The hotkey id of a WM_HOTKEY message given as a pointer to MSG, else None."""
    from ctypes import wintypes

    msg = wintypes.MSG.from_address(message)
    return int(msg.wParam) if msg.message == WM_HOTKEY else None


class MediaControls(QObject):
    """Pause, next and previous in the tray menu and on the media keys.

    Both work only while the music plays through this computer, as the playback card does.
    The keys are taken only then too: the rest of the time other programs get them.
    """

    def __init__(
        self,
        panel: Callable[[], PlaybackPanel],
        window_id: Callable[[], int],
        *,
        hotkeys: Hotkeys | None = None,
    ) -> None:
        super().__init__()
        self._panel = panel  # asked each time: the window builds its pages again
        self._window_id = window_id
        self._hotkeys = hotkeys
        self._keys_wanted = True
        self._registered: dict[int, Action] = {}  # hotkey id -> action
        self._window = 0
        self._separator: QAction | None = None
        self.now_playing = QAction()
        self.now_playing.setEnabled(False)
        self.pause = QAction()
        self.pause.triggered.connect(lambda: self.control("toggle_pause"))
        self.next = QAction()
        self.next.triggered.connect(lambda: self.control("next"))
        self.previous = QAction()
        self.previous.triggered.connect(lambda: self.control("previous"))
        self.refresh()

    @property
    def actions(self) -> tuple[QAction, ...]:
        return (self.now_playing, self.pause, self.next, self.previous)

    def add_to(self, menu: QMenu) -> None:
        """Put the controls at the top of a menu, with a line under them."""
        first = menu.actions()[0] if menu.actions() else None
        separator = QAction(menu)
        separator.setSeparator(True)
        for action in (*self.actions, separator):
            if first is None:
                menu.addAction(action)
            else:
                menu.insertAction(first, action)
        self._separator = separator
        self.refresh()

    def control(self, action: Action) -> None:
        self._panel().control(action)

    def set_keys_wanted(self, wanted: bool) -> None:
        self._keys_wanted = wanted
        self.refresh()

    @property
    def keys_active(self) -> bool:
        return bool(self._registered)

    def refresh(self) -> None:
        """Follow the playback card: what the menu shows and whether the keys are ours."""
        panel = self._panel()
        hosting = panel.hosting_here
        self.now_playing.setText(_short(panel.now_playing_text()) if hosting else "")
        self.now_playing.setVisible(hosting)
        if self._separator is not None:
            self._separator.setVisible(hosting)
        self.pause.setText(panel.pause.toolTip())
        for action, widget in (
            (self.pause, panel.pause),
            (self.next, panel.next),
            (self.previous, panel.previous),
        ):
            action.setVisible(hosting)
            action.setEnabled(widget.isEnabled())
        self.next.setText(t("Next"))
        self.previous.setText(t("Previous"))
        self._take_keys(hosting and self._keys_wanted)

    def _take_keys(self, take: bool) -> None:
        if take == self.keys_active:
            return
        hotkeys = self._hotkeys_api()
        if hotkeys is None:
            return
        if not take:
            for key_id in self._registered:
                hotkeys.unregister(self._window, key_id)
            self._registered.clear()
            return
        self._window = self._window_id()
        for offset, (key, action) in enumerate(MEDIA_KEYS.items()):
            key_id = _FIRST_ID + offset
            if hotkeys.register(self._window, key_id, key):
                self._registered[key_id] = action
            else:
                log.info("Media key %#x is taken by another program", key)

    def _hotkeys_api(self) -> Hotkeys | None:
        if self._hotkeys is None and sys.platform == "win32":
            try:
                self._hotkeys = WindowsHotkeys()
            except OSError:
                log.exception("Media keys are not available")
        return self._hotkeys

    def release(self) -> None:
        self._take_keys(False)

    def handle_hotkey(self, key_id: int) -> bool:
        """React to a pressed media key; False if the id is not one of ours."""
        action = self._registered.get(key_id)
        if action is None:
            return False
        self.control(action)
        return True

    def handle_native(self, event_type: Any, message: Any) -> bool:
        """For the window's nativeEvent: True if it was one of our keys."""
        if not self._registered or bytes(event_type) != b"windows_generic_MSG":
            return False
        key_id = hotkey_id(int(message))
        return key_id is not None and self.handle_hotkey(key_id)
