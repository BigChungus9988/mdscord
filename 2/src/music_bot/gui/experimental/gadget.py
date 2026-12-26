"""What every odd way to set the volume shares: its size, colors, fonts and the base class."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtGui import (
    QColor,
    QFont,
)
from PySide6.QtWidgets import (
    QWidget,
)

GADGET_W = 460
GADGET_H = 230
# How often the lab shows the volume the bot has (it climbs while the lab raises it).
REFRESH_MS = 120
FRAME_MS = 16


def tint(name: str, alpha: int = 255) -> QColor:
    color = QColor(name)
    color.setAlpha(alpha)
    return color


def blend(one: str, other: str, share: float) -> QColor:
    a, b = QColor(one), QColor(other)
    return QColor(
        round(a.red() + (b.red() - a.red()) * share),
        round(a.green() + (b.green() - a.green()) * share),
        round(a.blue() + (b.blue() - a.blue()) * share),
    )


def pixel_font(widget: QWidget, size: float, weight: QFont.Weight = QFont.Weight.Normal) -> QFont:
    font = QFont(widget.font())
    font.setPixelSize(round(size))
    font.setWeight(weight)
    return font


class Gadget(QWidget):
    """One way to set the volume. It says what it wants; the lab does the rest."""

    wanted = Signal(int)
    said = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self.setFixedSize(GADGET_W, GADGET_H)
        self.volume = 100  # the bot's volume, as the lab last showed it

    def show_volume(self, value: int) -> None:
        self.volume = value
        self.update()

    def follow(self, value: int) -> None:
        """The volume came to rest at `value` without this way's doing (another way, the other
        window, the bot). A way that keeps its own copy of the level takes it from here, so its
        next step starts from the real volume."""

    def started(self) -> None:
        """Its tab was opened."""

    def stopped(self) -> None:
        """Its tab was left, or the lab closed."""

    def window_moved(self, dx: int, dy: int) -> None:
        """A window was moved (only the spirit level cares)."""

    def hint(self) -> str:
        return ""

    def _want(self, value: int) -> None:
        self.wanted.emit(max(0, min(100, int(value))))
