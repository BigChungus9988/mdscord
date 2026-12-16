"""Drawn parts of the skins' player looks: VU meters, a volume knob and glowing text.

The VU meters swing with the music's rhythm while it plays; the window does not hear the
sound itself (the bot plays it in Discord), so they are a picture of a deck, not a measurement.
"""

import math
import random
import time

from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, QSize, QSizeF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QHideEvent,
    QImage,
    QKeyEvent,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QPixmap,
    QRadialGradient,
    QResizeEvent,
    QShowEvent,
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


def _art(kind: str) -> QPixmap | None:
    path = theme.art(kind)
    if path is None:
        return None
    key = path.as_posix()
    if key not in _ART:
        _ART[key] = QPixmap(key)
    picture = _ART[key]
    return None if picture.isNull() else picture


# The Synthwave sunset, in the units its two pictures were drawn in (tools/skin_art: 430 x 240).
SKY = QSizeF(430.0, 240.0)
HORIZON = 144.0
SUN_X, SUN_R = 215.0, 78.0
SUN_Y = HORIZON - SUN_R * 0.25  # the sun's middle: its top is 1.25 radii over the horizon
# The sun's glow, and the part of the sun where its stripes show (its lower half).
GLOW_RECT = QRectF(SUN_X - SUN_R * 1.8, HORIZON - SUN_R * 2.15, SUN_R * 3.6, SUN_R * 3.6)
STRIPES_RECT = QRectF(SUN_X - SUN_R, HORIZON - SUN_R * 0.62, 2 * SUN_R, SUN_R * 0.62)
SUN_AT = SUN_X / SKY.width()  # where the sun is across the pictures
FADE = 0.45  # see-through at the left edge, solid from this share of the width
FLOOR_LINES = 8  # lines across the floor, the last at the bottom edge
STRIPES = 7  # dark stripes over the lower half of the sun
FRAME_MS = 40  # 25 frames a second while the sunset moves
# On a slow computer or a large screen the frames come less often, so that drawing them
# takes at most this share of one processor core (up to SLOWEST_FRAME_MS between frames).
DRAWING_SHARE = 0.12
SLOWEST_FRAME_MS = 125
GRID_SECONDS = 1.6  # each line of the floor reaches the next one's place in this time
STRIPE_SECONDS = 2.8  # each stripe of the sun moves down to the next one's place
GLOW_SECONDS = 5.0  # the glow around the sun grows and fades back
PINK = QColor("#ff2a6d")
STRIPE_HIGH, STRIPE_LOW = QColor("#3b0b5c"), QColor("#7a1a6e")


def _sky_stars() -> list[tuple[float, float, float, float, float, float]]:
    """(x, y, radius, alpha, seconds, phase) of each star: the same sky as the old picture
    (the drawing's stars(), seed 0), less the stars behind the sun."""
    rnd, twinkle = random.Random(0), random.Random(1)
    found: list[tuple[float, float, float, float, float, float]] = []
    tall = SKY.height() * HORIZON / SKY.height() * 0.8
    for _ in range(int(SKY.width() * SKY.height() / 900)):
        x, y = rnd.random() * SKY.width(), rnd.random() * tall
        radius = rnd.choice([0.6, 0.8, 1.1])
        alpha = int(rnd.choice(["55", "88", "cc"]), 16) / 255
        seconds, phase = twinkle.uniform(2.2, 6.0), twinkle.random()
        if math.hypot(x - SUN_X, y - SUN_Y) > SUN_R + 1.5:
            found.append((x, y, radius, alpha, seconds, phase))
    return found


STARS = _sky_stars()


def _wave(now: float, seconds: float, phase: float = 0.0) -> float:
    """0..1..0 once every `seconds`."""
    return 0.5 - 0.5 * math.cos(2 * math.pi * (now / seconds + phase))


class Sunset:
    """The synthwave sunset as one picture: the sky and the sun, the stars, the sun's stripes,
    the mountains and the floor, then the floor's lines. At a moment `now` (seconds) the
    stars twinkle, the glow breathes, and the stripes and lines move toward the viewer; at 0
    it is the still sunset."""

    def __init__(self, back: QPixmap, front: QPixmap) -> None:
        self.back, self.front = back, front
        self._size = QSize()
        self._ratio = 0.0
        self._layers: tuple[QPixmap, QPixmap] | None = None
        self._frame = QImage()
        self._still_for: tuple[int, int, float] | None = None
        # Drawn once per size, so that a moving frame costs little: the sun's glow (made
        # lighter or darker by its opacity), and where the sun's stripes may show.
        self._glow = QImage()
        self._base = QImage()
        self._stripes = QImage()
        self._stripes_mask = QImage()

    def _fit(self, size: QSize, ratio: float) -> None:
        if size == self._size and ratio == self._ratio and self._layers is not None:
            return
        self._size, self._ratio = QSize(size), ratio
        pixels = QSize(round(size.width() * ratio), round(size.height() * ratio))
        layers = []
        for picture in (self.back, self.front):
            scaled = picture.scaled(
                pixels,
                Qt.AspectRatioMode.IgnoreAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            scaled.setDevicePixelRatio(ratio)
            layers.append(scaled)
        self._layers = (layers[0], layers[1])
        # The sky without anything that moves: each frame starts as a copy of it.
        self._base = QImage(pixels, QImage.Format.Format_ARGB32_Premultiplied)
        self._base.setDevicePixelRatio(ratio)
        self._base.fill(Qt.GlobalColor.transparent)
        painter = QPainter(self._base)
        painter.drawPixmap(0, 0, layers[0])
        painter.end()
        self._frame = QImage(pixels, QImage.Format.Format_ARGB32_Premultiplied)
        self._frame.setDevicePixelRatio(ratio)
        self._still_for = None
        center = GLOW_RECT.center()
        reach = GLOW_RECT.width() / 2
        self._glow = self._piece(GLOW_RECT)
        painter = self._sky_painter(self._glow, GLOW_RECT)
        light = QRadialGradient(center, reach)
        light.setColorAt(0, QColor(PINK))
        light.setColorAt(1, QColor(255, 42, 109, 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(light)
        painter.drawEllipse(center, reach, reach)
        painter.end()
        self._stripes = self._piece(STRIPES_RECT)
        self._stripes_mask = self._piece(STRIPES_RECT)
        painter = self._sky_painter(self._stripes_mask, STRIPES_RECT)
        disc = QPainterPath()
        disc.addEllipse(QPointF(SUN_X, SUN_Y), SUN_R, SUN_R)
        band = QPainterPath()
        band.addRect(STRIPES_RECT)
        painter.fillPath(disc.intersected(band), QColor(0, 0, 0, 255))
        painter.end()

    def _piece(self, sky: QRectF) -> QImage:
        """An empty picture for the part `sky` (in the 430 by 240 sky) at the current size."""
        scale_x = self._size.width() / SKY.width() * self._ratio
        scale_y = self._size.height() / SKY.height() * self._ratio
        piece = QImage(
            max(1, round(sky.width() * scale_x)),
            max(1, round(sky.height() * scale_y)),
            QImage.Format.Format_ARGB32_Premultiplied,
        )
        piece.fill(Qt.GlobalColor.transparent)
        return piece

    def _sky_painter(self, piece: QImage, sky: QRectF) -> QPainter:
        """A painter on `piece` that takes the sky's coordinates."""
        painter = QPainter(piece)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(piece.width() / sky.width(), piece.height() / sky.height())
        painter.translate(-sky.left(), -sky.top())
        return painter

    def _place(self, sky: QRectF) -> QRectF:
        """Where a part of the sky goes in the frame (logical pixels)."""
        scale_x = self._size.width() / SKY.width()
        scale_y = self._size.height() / SKY.height()
        return QRectF(
            sky.left() * scale_x, sky.top() * scale_y, sky.width() * scale_x, sky.height() * scale_y
        )

    def frame(self, size: QSize, ratio: float, now: float) -> QImage:
        """The sunset `size` (logical pixels) big; the picture is kept until the next call."""
        self._fit(size, ratio)
        key = (size.width(), size.height(), ratio)
        if now == 0.0 and self._still_for == key:
            return self._frame  # still: drawn once
        self._still_for = key if now == 0.0 else None
        assert self._layers is not None
        front = self._layers[1]
        painter = QPainter(self._frame)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        painter.drawImage(0, 0, self._base)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._paint_sun(painter, now)
        painter.scale(size.width() / SKY.width(), size.height() / SKY.height())
        self._paint_stars(painter, now)
        painter.resetTransform()
        painter.drawPixmap(0, 0, front)
        painter.scale(size.width() / SKY.width(), size.height() / SKY.height())
        self._paint_floor(painter, now)
        painter.resetTransform()
        # The left side fades out into the panel (the rest is left as it is).
        fade = QLinearGradient(0, 0, size.width() * FADE, 0)
        fade.setColorAt(0, QColor(0, 0, 0, 0))
        fade.setColorAt(1, QColor(0, 0, 0, 255))
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
        painter.fillRect(QRectF(0, 0, size.width() * FADE, size.height()), fade)
        painter.end()
        return self._frame

    def _paint_sun(self, painter: QPainter, now: float) -> None:
        """The glow around the sun breathes; the stripes over its lower half slide down and
        grow, a new one coming in at the top. Drawn in the frame's own pixels."""
        if now:
            painter.setOpacity(0.05 + 0.13 * _wave(now, GLOW_SECONDS))
            painter.drawImage(self._place(GLOW_RECT), self._glow)
            painter.setOpacity(1.0)
        stripes = self._stripes
        stripes.fill(Qt.GlobalColor.transparent)
        inner = self._sky_painter(stripes, STRIPES_RECT)
        inner.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        inner.setPen(Qt.PenStyle.NoPen)
        top = STRIPES_RECT.top()
        step = STRIPES_RECT.height() / STRIPES
        shift = (now / STRIPE_SECONDS) % 1.0
        for index in range(-1, STRIPES):
            place = index + shift
            tall = 1.5 + place * 1.3
            if tall <= 0:
                continue
            share = min(1.0, max(0.0, (place - 2.0) / 1.5))
            inner.setBrush(_mix(STRIPE_HIGH, STRIPE_LOW, share))
            inner.drawRect(QRectF(SUN_X - SUN_R - 2, top + place * step, 2 * SUN_R + 4, tall))
        # Only on the sun's disc.
        inner.resetTransform()
        inner.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
        inner.drawImage(0, 0, self._stripes_mask)
        inner.end()
        painter.drawImage(self._place(STRIPES_RECT), stripes)

    @staticmethod
    def _paint_stars(painter: QPainter, now: float) -> None:
        painter.setPen(Qt.PenStyle.NoPen)
        for x, y, radius, alpha, seconds, phase in STARS:
            light = 1.0 if not now else 0.25 + 0.75 * _wave(now, seconds, phase)
            painter.setBrush(QColor(255, 255, 255, round(255 * alpha * light)))
            painter.drawEllipse(QPointF(x, y), radius, radius)
            if now and alpha > 0.6 and light > 0.85:
                # The brightest ones flash a small cross at their peak.
                spark = QColor(255, 255, 255, round(150 * (light - 0.85) / 0.15))
                painter.setPen(QPen(spark, 0.35))
                arm = radius * 3.2
                painter.drawLine(QPointF(x - arm, y), QPointF(x + arm, y))
                painter.drawLine(QPointF(x, y - arm), QPointF(x, y + arm))
                painter.setPen(Qt.PenStyle.NoPen)

    @staticmethod
    def _paint_floor(painter: QPainter, now: float) -> None:
        """The floor's lines across, coming from the horizon toward the viewer."""
        floor = SKY.height() - HORIZON
        shift = (now / GRID_SECONDS) % 1.0
        for index in range(FLOOR_LINES + 1):
            place = index + shift
            if place <= 0:
                continue
            y = HORIZON + floor * (place / FLOOR_LINES) ** 2.1
            if y > SKY.height() + 1:
                break
            alpha = (0x77 + (0xCC - 0x77) * min(1.0, max(0.0, place - 3.0))) / 255
            alpha *= min(1.0, place)  # a new line comes out of the horizon
            color = QColor(PINK)
            color.setAlphaF(alpha)
            painter.setPen(QPen(color, 1.1))
            painter.drawLine(QPointF(0, y), QPointF(SKY.width(), y))


def _mix(one: QColor, other: QColor, share: float) -> QColor:
    return QColor(
        round(one.red() + (other.red() - one.red()) * share),
        round(one.green() + (other.green() - one.green()) * share),
        round(one.blue() + (other.blue() - one.blue()) * share),
    )


_SUNSETS: dict[tuple[int, int], Sunset] = {}


def _sunset() -> Sunset | None:
    back, front = _art("hero"), _art("hero_front")
    if back is None or front is None:
        return None
    key = (back.cacheKey(), front.cacheKey())
    if key not in _SUNSETS:
        _SUNSETS.clear()
        _SUNSETS[key] = Sunset(back, front)
    return _SUNSETS[key]


class Plate(QFrame):
    """A panel that gets screws in its corners, or the skin's sunset behind the track.

    The sunset moves while the panel shows on the screen (theme.animation): every FRAME_MS
    only its part of the panel is drawn again, less often where a frame takes long to draw
    (see DRAWING_SHARE). In a minimized or hidden window it stops.
    """

    def __init__(self) -> None:
        super().__init__()
        # In one column the sunset stays behind this widget (the cover), not under the title.
        self.art_behind: QWidget | None = None
        self._clock = QTimer(self)
        self._clock.setInterval(FRAME_MS)
        self._clock.timeout.connect(self._tick)
        self._watched: QWidget | None = None
        self._started = time.monotonic()
        # Each sunset panel has a picture of its own, kept between frames.
        self._picture: Sunset | None = None
        self._frame_ms = 0.0  # how long a moving frame takes to draw (smoothed)

    @property
    def animating(self) -> bool:
        return self._clock.isActive()

    def art_height(self) -> float:
        """How tall the sunset is drawn: the whole panel when wide, else down to the cover."""
        if self.width() >= 2 * self.height():
            return float(self.height())
        behind = self.art_behind
        if behind is None or not behind.isVisible():
            return 0.0
        return float(behind.geometry().bottom() + behind.geometry().top())

    def _sunset_shows(self) -> bool:
        return self.objectName() == "hero" and theme.decor("sunset") and self.art_height() > 0

    def _art_place(self) -> tuple[QRectF, QRectF] | None:
        """Where the sunset picture goes, and the part of the panel it may cover."""
        picture = _art("hero")
        if picture is None or not self._sunset_shows():
            return None
        inner = QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5)
        height = min(self.art_height(), inner.height())
        behind = self.art_behind
        ratio = picture.width() / max(1, picture.height())
        if height >= inner.height() - 1 or behind is None:
            # Wide: at the right edge, as tall as the panel.
            width = height * ratio
            place = QRectF(inner.right() - width, inner.top(), width, height)
            return place, inner.intersected(place)
        # One column: across the whole width down to under the cover, with the sun behind
        # the cover's middle (the bottom of the floor is cut off).
        tall = max(height, inner.width() / ratio)
        width = tall * ratio
        middle = behind.geometry().center().x()
        place = QRectF(middle - width * SUN_AT, inner.top(), width, tall)
        band = QRectF(inner.left(), inner.top(), inner.width(), height)
        return place, band

    # ----- moving -----

    def _should_move(self) -> bool:
        if not theme.animation or not self._sunset_shows() or not self.isVisible():
            return False
        window = self.window()
        return window.isVisible() and not window.isMinimized()

    def _sync(self) -> None:
        moving = self._should_move()
        if moving and not self._clock.isActive():
            self._clock.start()
        elif not moving and self._clock.isActive():
            self._clock.stop()
            self.update()  # back to the still picture

    def _pace(self, took_ms: float) -> None:
        """Space the frames so that drawing them stays a small share of one core."""
        self._frame_ms = took_ms if not self._frame_ms else 0.8 * self._frame_ms + 0.2 * took_ms
        wanted = round(self._frame_ms / DRAWING_SHARE)
        interval = min(SLOWEST_FRAME_MS, max(FRAME_MS, wanted))
        if abs(interval - self._clock.interval()) >= 5:
            self._clock.setInterval(interval)

    def _tick(self) -> None:
        if not self._should_move():
            self._sync()
            return
        place = self._art_place()
        if place is not None:
            self.update(place[1].toAlignedRect().adjusted(-1, -1, 1, 1))

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        window = self.window()
        if window is not self._watched and window is not self:
            if self._watched is not None:
                self._watched.removeEventFilter(self)
            window.installEventFilter(self)
            self._watched = window
        self._sync()

    def hideEvent(self, event: QHideEvent) -> None:
        super().hideEvent(event)
        self._sync()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._sync()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        # getattr: Qt may still ask while the plate is being taken apart.
        if watched is getattr(self, "_watched", None) and event.type() in (
            QEvent.Type.Show,
            QEvent.Type.Hide,
            QEvent.Type.WindowStateChange,
        ):
            # After Qt has applied the change.
            QTimer.singleShot(0, self._sync)
        return False

    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        found = self._art_place()
        sunset = _sunset() if found is not None else None
        if not theme.decor("screws") and sunset is None:
            return
        painter = QPainter(self)
        if found is not None and sunset is not None:
            place, band = found
            if self._picture is None or self._picture.back is not sunset.back:
                self._picture = Sunset(sunset.back, sunset.front)
            now = time.monotonic() - self._started if self._clock.isActive() else 0.0
            now = max(now, 1e-3) if self._clock.isActive() else 0.0
            size = QSize(max(1, round(place.width())), max(1, round(place.height())))
            began = time.perf_counter()
            image = self._picture.frame(size, self.devicePixelRatioF(), now)
            if now:
                self._pace((time.perf_counter() - began) * 1000)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            inner = QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5)
            clip = QPainterPath()
            clip.addRoundedRect(inner, 5, 5)
            painter.setClipRect(band)
            painter.setClipPath(clip, Qt.ClipOperation.IntersectClip)
            painter.drawImage(QPointF(round(place.left()), round(place.top())), image)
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
