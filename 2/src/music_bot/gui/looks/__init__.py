"""Skins whose client window is painted as its mockup (see base.Look).

A skin names its look in skins.Skin.look; `current()` is the look of the skin in use, or
None. The look's fonts come with the program (assets/fonts) and are loaded on first use.
"""

from __future__ import annotations

from functools import cache

from PySide6.QtGui import QFontDatabase

from .. import theme
from .base import Look


@cache
def _load_fonts() -> None:
    folder = theme.ASSETS / "fonts"
    for path in sorted(folder.glob("*")):
        if path.suffix.lower() in (".ttf", ".otf"):
            QFontDatabase.addApplicationFont(str(path))


_LOOKS: dict[str, Look] = {}


def by_name(name: str) -> Look | None:
    if name not in _LOOKS:
        import importlib

        classes = {"cassette": "Cassette", "lofi": "Lofi", "sketch": "Sketch", "vinyl": "Vinyl"}
        if name not in classes:
            return None
        module = importlib.import_module(f".{name}", __name__)
        _LOOKS[name] = getattr(module, classes[name])()
    return _LOOKS[name]


def current() -> Look | None:
    """The look of the skin in use (None: the skin is drawn by the style sheet alone)."""
    skin = theme.current_skin()
    name = getattr(skin, "look", None) if skin is not None else None
    if not name:
        return None
    _load_fonts()
    return by_name(name)
