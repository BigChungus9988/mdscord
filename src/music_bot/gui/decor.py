"""Drawn parts of the skins' player looks: VU meters, a volume knob and glowing text.

The VU meters swing with the music's rhythm while it plays; the window does not hear the
sound itself (the bot plays it in Discord), so they are a picture of a deck, not a measurement.
"""

import math
import random

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QKeyEvent,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QPixmap,
    QRadialGradient,
    QWheelEvent,
)
from PySide6.QtWidgets import QAbstractSlider, QFrame, QGraphicsDropShadowEffect, QWidget

from . import theme

VU_SIZE = QSize(112, 84)
KNOB_SIZE = 66
VU_FRAME_MS = 50


def paint_screws(widget: QWidget, painter: QPainter, inset: float = 9.0) -> None:
    """Four small screw heads in the corners of a panel, as on a metal deck."""
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    w, h = widget.width(), widget.height()
    for x, y in ((inset, inset), (w - inset, inset), (inset, h - inset), (w - inset, h - inset)):
        head = QLinearGradient(x - 4, y - 4, x + 4, y + 4)
        head.setColorAt(0, QColor("#f4f5f7"))
        head.setColorAt(1, QColor("#7d828a"))
        painter.setPen(QPen(QColor("#151515"), 0.8))
        painter.setBrush(head)
        painter.drawEllipse(QPointF(x, y), 4.2, 4.2)
        painter.setPen(QPen(QColor("#4a4d52"), 1.1))
        painter.drawLine(QPointF(x - 2.6, y + 1.2), QPointF(x + 2.6, y - 1.2))


_ART: dict[str, QPixmap] = {}


def _hero_art() -> QPixmap | None:
    path = theme.art("hero")
    if path is None:
        return None
    key = path.as_posix()
    if key not in _ART:
        _ART[key] = QPixmap(key)
    picture = _ART[key]
    return None if picture.isNull() else picture


SUN_AT = 0.515  # where the sun is across the skin's hero picture (synthwave-hero.png)


class Plate(QFrame):
    """A panel that gets screws in its corners, or the skin's sunset behind the track."""

    def __init__(self) -> None:
        super().__init__()
        # In one column the sunset stays behind this widget (the cover), not under the title.
        self.art_behind: QWidget | None = None

    def art_height(self) -> float:
        """How tall the sunset is drawn: the whole panel when wide, else down to the cover."""
        if self.width() >= 2 * self.height():
            return float(self.height())
        behind = self.art_behind
        if behind is None or not behind.isVisible():
            return 0.0
        return float(behind.geometry().bottom() + behind.geometry().top())

    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        sunset = self.objectName() == "hero" and theme.decor("sunset")
        band = self.art_height() if sunset else 0.0
        picture = _hero_art() if band > 0 else None
        if not theme.decor("screws") and picture is None:
            return
        painter = QPainter(self)
        if picture is not None:
            # At the right edge, as tall as the band, inside the panel's rounded border.
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            inner = QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5)
            clip = QPainterPath()
            clip.addRoundedRect(inner, 5, 5)
            painter.setClipPath(clip)
            height = min(band, inner.height())
            behind = self.art_behind
            if height >= inner.height() - 1 or behind is None:
                # Wide: at the right edge, as tall as the panel.
                width = picture.width() * height / max(1, picture.height())
                place = QRectF(inner.right() - width, inner.top(), width, height)
            else:
                # One column: across the whole width down to under the cover, with the sun
                # behind the cover's middle (the bottom of the grid is cut off).
                scale = max(height / max(1, picture.height()), inner.width() / picture.width())
                width, tall = picture.width() * scale, picture.height() * scale
                middle = behind.geometry().center().x()
                place = QRectF(middle - width * SUN_AT, inner.top(), width, tall)
                painter.setClipRect(QRectF(inner.left(), inner.top(), inner.width(), height))
                painter.setClipPath(clip, Qt.ClipOperation.IntersectClip)
            painter.drawPixmap(place, picture, QRectF(picture.rect()))
            painter.setClipping(False)
        if theme.decor("screws"):
            paint_screws(self, painter)
        painter.end()


def glow(widget: QWidget, color: str, radius: float = 14.0) -> None:
    """Let `widget` glow in `color`, like the text of a lit display."""
    effect = QGraphicsDropShadowEffect(widget)
    halo = QColor(color)
    halo.setAlpha(150)
    effect.setColor(halo)
    effect.setBlurRadius(radius)
    effect.setOffset(0, 0)
    widget.setGraphicsEffect(effect)


class VuMeter(QWidget):
    """One VU meter: a cream face, a scale with a red end and a needle."""

    def __init__(self, channel: str, seed: int) -> None:
        super().__init__()
        self.channel = channel
        self.setFixedSize(VU_SIZE)
        self._random = random.Random(seed)
        self._level = 0.0
        self._target = 0.0
        self._active = False
        self._timer = QTimer(self)
        self._timer.setInterval(VU_FRAME_MS)
        self._timer.timeout.connect(self._step)

    @property
    def level(self) -> float:
        return self._level

    def set_active(self, active: bool) -> None:
        """Swing while music plays; rest at zero otherwise."""
        if active == self._active:
            return
        self._active = active
        if active:
            self._timer.start()
        elif self._level <= 0.01:
            self._timer.stop()
        else:
            self._timer.start()  # let the needle fall back first

    def set_level(self, level: float) -> None:
        self._level = self._target = max(0.0, min(level, 1.0))
        self.update()

    def _step(self) -> None:
        if self._active:
            if self._random.random() < 0.35:
                self._target = 0.45 + self._random.random() * 0.45
            self._level += (self._target - self._level) * 0.35
        else:
            self._level *= 0.75
            if self._level < 0.01:
                self._level = 0.0
                self._timer.stop()
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#0c0c0d"))
        painter.drawRoundedRect(QRectF(0, 0, w, h), 6, 6)
        face = QLinearGradient(0, 3, 0, h - 3)
        face.setColorAt(0, QColor("#fff3d2"))
        face.setColorAt(1, QColor("#e9d6a6"))
        painter.setBrush(face)
        painter.drawRoundedRect(QRectF(3, 3, w - 6, h - 6), 4, 4)
        light = QRadialGradient(QPointF(w / 2, h * 0.6), w * 0.45)
        light.setColorAt(0, QColor(255, 207, 110, 90))
        light.setColorAt(1, QColor(255, 207, 110, 0))
        painter.setBrush(light)
        painter.drawRoundedRect(QRectF(3, 3, w - 6, h - 6), 4, 4)

        cx, cy, r = w / 2, h - 10.0, h * 0.78
        ink, red = QColor("#3a2f1d"), QColor("#c0392b")
        for i in range(11):
            angle = math.radians(-140 + i * 10)
            outer = 0.97 if i % 2 == 0 else 0.93
            painter.setPen(QPen(red if i >= 8 else ink, 1.1))
            painter.drawLine(
                QPointF(cx + math.cos(angle) * r * 0.86, cy + math.sin(angle) * r * 0.86),
                QPointF(cx + math.cos(angle) * r * outer, cy + math.sin(angle) * r * outer),
            )
        arc = QRectF(cx - r * 0.9, cy - r * 0.9, r * 1.8, r * 1.8)
        painter.setPen(QPen(ink, 0.9))
        painter.drawArc(arc, -220 * 16, -82 * 16)
        painter.setPen(QPen(red, 1.6))
        painter.drawArc(arc, -302 * 16, -18 * 16)

        angle = math.radians(-140 + self._level * 100)
        painter.setPen(QPen(QColor("#1b1b1b"), 1.3))
        painter.drawLine(
            QPointF(cx, cy),
            QPointF(cx + math.cos(angle) * r * 0.98, cy + math.sin(angle) * r * 0.98),
        )
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#1b1b1b"))
        painter.drawEllipse(QPointF(cx, cy), 5, 5)
        font = painter.font()
        font.setPointSizeF(6.5)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(ink)
        painter.drawText(QRectF(9, h - 20, 30, 14), Qt.AlignmentFlag.AlignLeft, "VU")
        painter.drawText(QRectF(w - 39, h - 20, 30, 14), Qt.AlignmentFlag.AlignRight, self.channel)
        painter.end()


class Knob(QAbstractSlider):
    """A round volume knob with a ring of lamps; turned by dragging around it or by the keys.

    Like PickSlider, it reports the value as it turns (valueChanged) and once more when it is
    let go (picked), and leaves the mouse wheel to the page.
    """

    picked = Signal(int)
    _START = 135.0  # degrees, clockwise from the right: the lowest value, bottom left
    _SPAN = 270.0

    def __init__(self) -> None:
        super().__init__()
        self.setRange(0, 100)
        self.setFixedSize(KNOB_SIZE, KNOB_SIZE)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._dragging = False
        self._grip_angle = 0.0  # where the pointer was, while dragging
        self._turned = 0.0  # how far the drag has turned the knob, in degrees

    @property
    def dragging(self) -> bool:
        return self._dragging

    def show_value(self, value: int) -> None:
        if not self._dragging:
            self.blockSignals(True)
            self.setValue(value)
            self.blockSignals(False)
            self.update()

    def _angle(self, point: QPointF) -> float:
        """Degrees clockwise from the right, around the knob's centre."""
        dx, dy = point.x() - self.width() / 2, point.y() - self.height() / 2
        return math.degrees(math.atan2(dy, dx)) % 360

    def _turn_at(self, point: QPointF) -> float:
        """How far from the lowest end a point is, in degrees: below 0 or past the span in the
        gap at the bottom, each half of the gap belonging to the end next to it."""
        turned = (self._angle(point) - self._START) % 360
        if turned > self._SPAN + (360 - self._SPAN) / 2:
            turned -= 360
        return turned

    def _value_of(self, turned: float) -> int:
        share = max(0.0, min(turned / self._SPAN, 1.0))
        return self.minimum() + round(share * (self.maximum() - self.minimum()))

    def value_at(self, point: QPointF) -> int:
        """The value for a point around the knob (the dead zone at the bottom keeps the end)."""
        return self._value_of(self._turn_at(point))

    def _follow(self, point: QPointF) -> None:
        """Turn with the pointer from where it was, like a real knob: going past an end stops
        there (and has to come back the same way) instead of jumping to the other end."""
        angle = self._angle(point)
        step = (angle - self._grip_angle + 180) % 360 - 180
        self._grip_angle = angle
        gap = 360 - self._SPAN
        self._turned = max(-gap, min(self._turned + step, self._SPAN + gap))
        self.setValue(self._value_of(self._turned))

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton or not self.isEnabled():
            super().mousePressEvent(event)
            return
        self._dragging = True
        point = event.position()
        self._grip_angle = self._angle(point)
        self._turned = self._turn_at(point)
        self.setValue(self._value_of(self._turned))
        event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._dragging:
            self._follow(event.position())
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if not self._dragging:
            super().mouseReleaseEvent(event)
            return
        self._dragging = False
        self._follow(event.position())
        event.accept()
        self.picked.emit(self.value())

    def wheelEvent(self, event: QWheelEvent) -> None:
        event.ignore()

    def keyReleaseEvent(self, event: QKeyEvent) -> None:
        super().keyReleaseEvent(event)
        if not event.isAutoRepeat() and event.key() in (
            Qt.Key.Key_Left,
            Qt.Key.Key_Right,
            Qt.Key.Key_Up,
            Qt.Key.Key_Down,
            Qt.Key.Key_PageUp,
            Qt.Key.Key_PageDown,
            Qt.Key.Key_Home,
            Qt.Key.Key_End,
        ):
            self.picked.emit(self.value())

    def sliderChange(self, change: QAbstractSlider.SliderChange) -> None:
        super().sliderChange(change)
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        cx, cy = self.width() / 2, self.height() / 2
        r = self.width() / 2 - 11
        span = max(1, self.maximum() - self.minimum())
        share = (self.value() - self.minimum()) / span
        accent = QColor(theme.ACCENT)
        painter.setPen(Qt.PenStyle.NoPen)
        for i in range(21):
            angle = math.radians(self._START + i * self._SPAN / 20)
            lit = i / 20 <= share + 1e-9 and self.isEnabled()
            painter.setBrush(accent if lit else QColor("#4a4a4d"))
            painter.drawEllipse(
                QPointF(cx + math.cos(angle) * (r + 8), cy + math.sin(angle) * (r + 8)), 1.8, 1.8
            )
        shadow = QRadialGradient(QPointF(cx, cy + 3), r + 4)
        shadow.setColorAt(0.8, QColor(0, 0, 0, 120))
        shadow.setColorAt(1, QColor(0, 0, 0, 0))
        painter.setBrush(shadow)
        painter.drawEllipse(QPointF(cx, cy + 3), r + 4, r + 4)
        rim = QLinearGradient(cx - r, cy - r, cx + r, cy + r)
        rim.setColorAt(0, QColor("#f2f3f5"))
        rim.setColorAt(1, QColor("#8d9299"))
        painter.setBrush(rim)
        painter.drawEllipse(QPointF(cx, cy), r, r)
        cap = QLinearGradient(cx + r, cy + r, cx - r, cy - r)
        cap.setColorAt(0, QColor("#e9ebee"))
        cap.setColorAt(1, QColor("#a4a9b0"))
        painter.setBrush(cap)
        painter.drawEllipse(QPointF(cx, cy), r * 0.74, r * 0.74)
        angle = math.radians(self._START + share * self._SPAN)
        pen = QPen(QColor("#ff8a1c") if self.isEnabled() else QColor("#77705f"), 2.4)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawLine(
            QPointF(cx + math.cos(angle) * r * 0.25, cy + math.sin(angle) * r * 0.25),
            QPointF(cx + math.cos(angle) * r * 0.62, cy + math.sin(angle) * r * 0.62),
        )
        if self.hasFocus():
            painter.setPen(QPen(accent, 1.2, Qt.PenStyle.DotLine))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(QPointF(cx, cy), r + 2, r + 2)
        painter.end()


def paint_segments(slider: QAbstractSlider, painter: QPainter, *, bars: bool) -> None:
    """Draw a slider as lit segments (a progress bar) or as rising bars (a volume)."""
    w, h = slider.width(), slider.height()
    span = max(1, slider.maximum() - slider.minimum())
    share = (slider.value() - slider.minimum()) / span
    enabled = slider.isEnabled()
    low = QColor(theme.color("segmentLow", theme.ACCENT))
    high = QColor(theme.color("segmentHigh", theme.ACCENT))
    off = QColor(theme.color("segmentOff", theme.BORDER))
    painter.setPen(Qt.PenStyle.NoPen)
    if bars:
        count = 16
        gap = 3.0
        step = w / count
        for i in range(count):
            lit = enabled and (i + 0.5) / count <= share
            height = h * (0.35 + 0.65 * (i + 1) / count)
            color = _between(low, high, i / (count - 1)) if lit else off
            painter.setBrush(color)
            painter.drawRoundedRect(QRectF(i * step, h - height, step - gap, height), 1.5, 1.5)
        return
    count = max(12, int(w // 13))
    step = w / count
    height = min(12.0, h - 6.0)
    top = (h - height) / 2
    for i in range(count):
        lit = enabled and i / count < share
        painter.setBrush(_between(low, high, i / count) if lit else off)
        painter.drawRoundedRect(QRectF(i * step, top, step - 2.6, height), 1.5, 1.5)
    if enabled and share > 0:
        x = min(w * share, w - 4)
        halo = QRadialGradient(QPointF(x, h / 2), 16)
        color = QColor(high)
        color.setAlpha(110)
        halo.setColorAt(0, color)
        color.setAlpha(0)
        halo.setColorAt(1, color)
        painter.setBrush(halo)
        painter.drawEllipse(QPointF(x, h / 2), 16, 16)


def _between(one: QColor, other: QColor, share: float) -> QColor:
    return QColor(
        round(one.red() + (other.red() - one.red()) * share),
        round(one.green() + (other.green() - one.green()) * share),
        round(one.blue() + (other.blue() - one.blue()) * share),
    )
