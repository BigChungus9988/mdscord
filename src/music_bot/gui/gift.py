"""The gift button: a wrapped box that adds one set track to the queue.

It shows only while the interface is in Ukrainian and a gift track is set (GIFT_TRACK in .env,
put there by the Client exe page and by the client MusicBot.exe). The box sways now and then,
sparkles twinkle around it, and when it is pressed the lid jumps and confetti flies out.
It sits in the window's layout (the main window's sidebar, the friends' window's header), never
over other controls: a box floating over a page took the clicks meant for the buttons under it.
"""

import math

from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QPoint,
    QPointF,
    QRectF,
    Qt,
    QVariantAnimation,
)
from PySide6.QtGui import (
    QColor,
    QEnterEvent,
    QFocusEvent,
    QHideEvent,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QShowEvent,
)
from PySide6.QtWidgets import QAbstractButton, QToolTip, QWidget

from ..core import i18n
from ..core.i18n import t
from .playback import PlaybackPanel

SIZE = 72  # the side the box is drawn for, in logical pixels; a smaller button scales it down
GIFT_LANGUAGE = "uk"

# The box is blue with a yellow ribbon.
_BOX = QColor("#1f6fd6")
_BOX_DARK = QColor("#1857ad")
_LID = QColor("#2b7ee8")
_RIBBON = QColor("#ffd23f")
_RIBBON_DARK = QColor("#e8b400")
_SPARKLE = QColor("#ffd23f")
_SPARKLES = ((10.0, 18.0, 5.0), (62.0, 14.0, 6.0), (60.0, 44.0, 4.0))  # x, y, radius
_CONFETTI = ("#ffd23f", "#2b7ee8", "#ff5f8f", "#3ecf8e", "#ffffff")


def _star(center: QPointF, radius: float) -> QPainterPath:
    """A four-pointed sparkle."""
    path = QPainterPath()
    inner = radius * 0.32
    for index in range(8):
        angle = math.pi / 4 * index - math.pi / 2
        length = radius if index % 2 == 0 else inner
        x = center.x() + math.cos(angle) * length
        point = QPointF(x, center.y() + math.sin(angle) * length)
        if index == 0:
            path.moveTo(point)
        else:
            path.lineTo(point)
    path.closeSubpath()
    return path


class GiftButton(QAbstractButton):
    """The gift, size x size pixels, for a place in a layout."""

    def __init__(self, parent: QWidget | None = None, *, size: int = SIZE) -> None:
        super().__init__(parent)
        self._size = size
        self.setObjectName("gift")
        self.setFixedSize(size, size)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setToolTip(t("A gift: one track to the queue"))
        self.setAccessibleName(t("A gift: one track to the queue"))
        self.track = ""
        self._hover = False
        # The focus ring shows only when Tab brought the focus here, not when the window opened
        # with the gift as its first control.
        self._keyboard_focus = False
        # One slow cycle: a sway at its start, then a rest; the sparkles twinkle all the time.
        self._idle = QVariantAnimation(self)
        self._idle.setStartValue(0.0)
        self._idle.setEndValue(1.0)
        self._idle.setDuration(2600)
        self._idle.setLoopCount(-1)
        self._idle.valueChanged.connect(self.update)
        # A burst when the gift is opened.
        self._burst = QVariantAnimation(self)
        self._burst.setStartValue(0.0)
        self._burst.setEndValue(1.0)
        self._burst.setDuration(900)
        self._burst.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._burst.valueChanged.connect(self.update)
        self.hide()

    # ----- what the window tells it -----

    def set_track(self, track: str | None) -> None:
        """Show the gift for this track while the interface is in Ukrainian; hide it otherwise."""
        self.track = (track or "").strip()
        self.setVisible(bool(self.track) and i18n.language() == GIFT_LANGUAGE)

    def open(self, playback: PlaybackPanel) -> bool:
        """Send the track to the queue, with the burst and a word next to the box."""
        problem = playback.send_gift(self.track)
        if problem is None:
            self._burst.stop()
            self._burst.start()
            text = t("The gift is on its way to the queue!")
        else:
            text = problem
        QToolTip.showText(self.mapToGlobal(QPoint(-8, -10)), text, self)
        return problem is None

    # ----- the sway runs only while the box can be seen -----

    def showEvent(self, event: QShowEvent) -> None:
        self._idle.start()
        super().showEvent(event)

    def hideEvent(self, event: QHideEvent) -> None:
        # Also when the window goes to the tray: a looping animation would wake the program
        # some 60 times a second for as long as the bot runs.
        self._idle.stop()
        self._burst.stop()
        super().hideEvent(event)

    def focusInEvent(self, event: QFocusEvent) -> None:
        self._keyboard_focus = event.reason() in (
            Qt.FocusReason.TabFocusReason,
            Qt.FocusReason.BacktabFocusReason,
        )
        super().focusInEvent(event)

    def focusOutEvent(self, event: QFocusEvent) -> None:
        self._keyboard_focus = False
        super().focusOutEvent(event)

    def enterEvent(self, event: QEnterEvent) -> None:
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event: QEvent) -> None:
        self._hover = False
        self.update()
        super().leaveEvent(event)

    # ----- drawing -----

    def paintEvent(self, event: QPaintEvent) -> None:
        phase = float(self._idle.currentValue() or 0.0)
        burst = float(self._burst.currentValue() or 0.0) if self._burst.state() else 0.0
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(self._size / SIZE, self._size / SIZE)  # drawn for SIZE, fitted to the button
        center_x = SIZE / 2

        # The sway: a few swings at the start of each cycle, dying away.
        sway = 0.0
        hop = 0.0
        if phase < 0.35:
            local = phase / 0.35
            fade = 1.0 - local
            sway = math.sin(local * math.pi * 4) * 9.0 * fade
            hop = abs(math.sin(local * math.pi * 4)) * 2.5 * fade
        if self._hover or self.isDown():
            hop += 2.0

        # A soft shadow on the floor, smaller while the box is up.
        painter.setPen(Qt.PenStyle.NoPen)
        shadow = QColor(0, 0, 0, 55)
        painter.setBrush(shadow)
        width = 34 - hop * 2
        painter.drawEllipse(QRectF(center_x - width / 2, SIZE - 12, width, 7))

        # Sparkles around the box.
        for index, (x, y, radius) in enumerate(_SPARKLES):
            glow = (math.sin((phase + index / 3) * math.pi * 2) + 1) / 2
            color = QColor(_SPARKLE)
            color.setAlphaF(0.25 + 0.75 * glow)
            painter.setBrush(color)
            painter.drawPath(_star(QPointF(x, y), radius * (0.6 + 0.4 * glow)))

        painter.save()
        base_y = SIZE - 14 - hop
        painter.translate(center_x, base_y)
        painter.rotate(sway)
        scale = 1.06 if self._hover else 1.0
        painter.scale(scale, scale)
        self._draw_box(painter, burst)
        painter.restore()

        if burst > 0:
            self._draw_confetti(painter, burst, QPointF(center_x, base_y - 30))
        if self.hasFocus() and self._keyboard_focus:
            pen = QPen(_RIBBON, 2)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(QRectF(2, 2, SIZE - 4, SIZE - 4), 12, 12)
        painter.end()

    def _draw_box(self, painter: QPainter, burst: float) -> None:
        """The box with its bottom at (0, 0), drawn up from there."""
        painter.setPen(QPen(_BOX_DARK, 1.5))
        # The box itself.
        painter.setBrush(_BOX)
        painter.drawRoundedRect(QRectF(-17, -28, 34, 28), 4, 4)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(0, 0, 0, 40))
        painter.drawRect(QRectF(-17, -28, 34, 4))  # the lid's shadow on the box
        painter.setBrush(_RIBBON)
        painter.drawRect(QRectF(-4, -28, 8, 28))

        # The lid jumps up and tilts when the gift is opened.
        lift = math.sin(min(burst, 1.0) * math.pi) * 9 if burst > 0 else 0.0
        tilt = math.sin(min(burst, 1.0) * math.pi) * -18 if burst > 0 else 0.0
        painter.save()
        painter.translate(0, -30 - lift)
        painter.rotate(tilt)
        painter.setPen(QPen(_BOX_DARK, 1.5))
        painter.setBrush(_LID)
        painter.drawRoundedRect(QRectF(-20, -9, 40, 10), 3, 3)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(_RIBBON)
        painter.drawRect(QRectF(-4, -9, 8, 10))
        # The bow: two loops and a knot.
        painter.setPen(QPen(_RIBBON_DARK, 1.2))
        for side in (-1, 1):
            loop = QPainterPath()
            loop.moveTo(0, -9)
            loop.cubicTo(side * 4, -22, side * 16, -20, side * 11, -10)
            loop.cubicTo(side * 8, -7, side * 3, -8, 0, -9)
            painter.drawPath(loop)
        painter.setBrush(_RIBBON_DARK)
        painter.drawEllipse(QRectF(-3.5, -12.5, 7, 7))
        painter.restore()

        # A little shine on the box.
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 255, 255, 60))
        painter.drawRoundedRect(QRectF(-14, -24, 6, 16), 3, 3)

    def _draw_confetti(self, painter: QPainter, burst: float, origin: QPointF) -> None:
        painter.setPen(Qt.PenStyle.NoPen)
        fade = 1.0 - burst
        for index in range(14):
            angle = -math.pi / 2 + (index - 6.5) * 0.22
            distance = 6 + burst * (18 + (index % 3) * 4)
            x = origin.x() + math.cos(angle) * distance
            y = origin.y() + math.sin(angle) * distance + burst * burst * 10
            color = QColor(_CONFETTI[index % len(_CONFETTI)])
            color.setAlphaF(max(0.0, fade))
            painter.setBrush(color)
            painter.save()
            painter.translate(x, y)
            painter.rotate(index * 40 + burst * 360)
            painter.drawRect(QRectF(-2, -1.2, 4, 2.4))
            painter.restore()
