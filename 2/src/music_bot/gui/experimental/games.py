"""Games of luck and trade for the volume: shooting gallery, dice, slot machine, scales and
a shopkeeper to haggle with.
"""

from __future__ import annotations

import math
import random
import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QPolygonF,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

from ...core.i18n import t
from .. import theme
from .gadget import FRAME_MS, GADGET_H, GADGET_W, Gadget, blend, pixel_font, tint

# ----- 8. shooting gallery -----

GALLERY_VALUES = (0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100)
GALLERY_R = 19.0  # a target's radius
GALLERY_ROWS = (62.0, 132.0)  # the rows' middles
GALLERY_SPEEDS = (70.0, -105.0)  # pixels a second; the second row goes the other way


class Gallery(Gadget):
    """Targets with numbers ride along two rows; the one you hit is the volume."""

    NAME = "gallery"
    TARGETS_IN_ROW = 5

    def __init__(self, seed: int | None = None) -> None:
        super().__init__()
        self.random = random.Random(seed)
        self.offset = 0.0  # seconds the targets have travelled
        self.targets: list[list[int]] = [
            self.random.sample(GALLERY_VALUES, self.TARGETS_IN_ROW) for _ in GALLERY_ROWS
        ]
        self.hit: tuple[int, int] | None = None  # row, place in it
        self.hit_until = 0.0
        self.holes: list[QPointF] = []  # where the shots went, for a moment
        self._last = time.monotonic()
        self._timer = QTimer(self)
        self._timer.setInterval(FRAME_MS)
        self._timer.timeout.connect(self._ride)
        self.setCursor(Qt.CursorShape.CrossCursor)

    def hint(self) -> str:
        return t("Shoot a target: the volume is the number you hit.")

    def started(self) -> None:
        self._last = time.monotonic()
        self._timer.start()

    def stopped(self) -> None:
        self._timer.stop()

    def _ride(self) -> None:
        now = time.monotonic()
        self.advance(min(0.05, now - self._last))
        self._last = now

    def advance(self, dt: float) -> None:
        self.offset += dt
        if self.hit is not None and time.monotonic() > self.hit_until:
            row, place = self.hit
            self.targets[row][place] = self.random.choice(GALLERY_VALUES)  # a new one comes up
            self.hit = None
        self.update()

    def target_center(self, row: int, place: int) -> QPointF:
        gap = GADGET_W / self.TARGETS_IN_ROW
        x = (place * gap + self.offset * GALLERY_SPEEDS[row]) % GADGET_W
        return QPointF(x, GALLERY_ROWS[row])

    def target_at(self, point: QPointF) -> tuple[int, int] | None:
        for row in range(len(GALLERY_ROWS)):
            for place in range(self.TARGETS_IN_ROW):
                center = self.target_center(row, place)
                # a target running off one side shows on the other too
                for shift in (-GADGET_W, 0.0, GADGET_W):
                    dx = point.x() - (center.x() + shift)
                    if math.hypot(dx, point.y() - center.y()) <= GALLERY_R:
                        return row, place
        return None

    def shoot(self, point: QPointF) -> int | None:
        self.holes = [*self.holes[-4:], QPointF(point)]
        found = self.target_at(point)
        if found is None or found == self.hit:
            self.said.emit(self.random.choice([t("Missed!"), t("Into the wall"), t("Pew… miss")]))
            self.update()
            return None
        row, place = found
        value = self.targets[row][place]
        self.hit = found
        self.hit_until = time.monotonic() + 0.6
        self.said.emit(t("Bullseye! {value}%", value=value))
        self._want(value)
        self.update()
        return value

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.shoot(event.position())

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        # the booth: two rails with a striped awning
        stripe = GADGET_W / 12
        for index in range(12):
            p.setBrush(QColor(theme.RED) if index % 2 == 0 else QColor("#f4efe6"))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRect(QRectF(index * stripe, 0, stripe + 0.5, 16))
        for y in GALLERY_ROWS:
            p.setPen(QPen(blend(theme.BG_CARD, theme.TEXT, 0.25), 3))
            p.drawLine(QPointF(0, y + GALLERY_R + 8), QPointF(GADGET_W, y + GALLERY_R + 8))
        for row in range(len(GALLERY_ROWS)):
            for place, value in enumerate(self.targets[row]):
                center = self.target_center(row, place)
                for shift in (-GADGET_W, 0.0, GADGET_W):
                    x = center.x() + shift
                    if -GALLERY_R <= x <= GADGET_W + GALLERY_R:
                        self._target(p, QPointF(x, center.y()), value, (row, place) == self.hit)
        p.setBrush(QColor("#1b1b1f"))
        p.setPen(Qt.PenStyle.NoPen)
        for hole in self.holes:
            p.drawEllipse(hole, 3, 3)
        # the gun's sight line at the bottom
        p.setPen(QColor(theme.MUTED))
        p.setFont(pixel_font(self, 12))
        p.drawText(
            QRectF(0, GADGET_H - 40, GADGET_W, 20),
            Qt.AlignmentFlag.AlignCenter,
            t("Volume {value}%", value=self.volume),
        )
        p.end()

    def _target(self, p: QPainter, center: QPointF, value: int, hit: bool) -> None:
        if hit:
            # knocked down: the target lies flat
            p.setBrush(blend(theme.BG_CARD, theme.TEXT, 0.3))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRoundedRect(
                QRectF(center.x() - GALLERY_R, center.y() + GALLERY_R, 2 * GALLERY_R, 7), 3, 3
            )
            return
        p.setPen(QPen(blend(theme.BG_CARD, theme.TEXT, 0.4), 2))
        p.drawLine(
            QPointF(center.x(), center.y() + GALLERY_R), QPointF(center.x(), center.y() + 27)
        )
        for radius, color in (
            (GALLERY_R, "#ffffff"),
            (GALLERY_R * 0.72, theme.RED),
            (GALLERY_R * 0.46, "#ffffff"),
        ):
            p.setBrush(QColor(color))
            p.setPen(QPen(QColor("#1b1b1f"), 1))
            p.drawEllipse(center, radius, radius)
        p.setPen(QColor("#1b1b1f"))
        p.setFont(pixel_font(self, 11 if value == 100 else 12, QFont.Weight.Black))
        p.drawText(
            QRectF(center.x() - 16, center.y() - 9, 32, 18),
            Qt.AlignmentFlag.AlignCenter,
            str(value),
        )


# ----- 9. dice -----

DICE_FACTOR = 8
DICE_ROLL_SECONDS = 0.9


def dice_value(one: int, two: int) -> int:
    """Two dice make the volume: their sum times eight (2 to 12 is 16% to 96%)."""
    return min(100, (one + two) * DICE_FACTOR)


class Dice(Gadget):
    NAME = "dice"

    def __init__(self, seed: int | None = None) -> None:
        super().__init__()
        self.random = random.Random(seed)
        self.faces = [3, 4]
        self.angles = [8.0, -12.0]
        self.result: int | None = None
        self._until = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(70)
        self._timer.timeout.connect(self._tumble)
        self.roll_button = QPushButton(t("Roll"), self)
        self.roll_button.setObjectName("labAction")
        self.roll_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.roll_button.setGeometry(300, 150, 130, 40)
        self.roll_button.clicked.connect(self.roll)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def hint(self) -> str:
        return t("Throw two dice: the volume is their sum times 8.")

    @property
    def rolling(self) -> bool:
        return self._timer.isActive()

    def roll(self) -> None:
        if self.rolling:
            return
        self.result = None
        self._until = time.monotonic() + DICE_ROLL_SECONDS
        self._timer.start()
        self.said.emit(t("Rattle rattle…"))

    def _tumble(self) -> None:
        if time.monotonic() >= self._until:
            self.finish()
            return
        self.faces = [self.random.randint(1, 6) for _ in self.faces]
        self.angles = [self.random.uniform(-35, 35) for _ in self.angles]
        self.update()

    def finish(self) -> None:
        """The dice stop (now, if they were still rolling)."""
        self._timer.stop()
        self.faces = [self.random.randint(1, 6) for _ in self.faces]
        self.angles = [self.random.uniform(-14, 14) for _ in self.angles]
        one, two = self.faces
        self.result = dice_value(one, two)
        if one == two == 6:
            line = t("Two sixes! {value}%", value=self.result)
        elif one == two == 1:
            line = t("Snake eyes: {value}%", value=self.result)
        else:
            line = t(
                "{one} + {two} = {sum}, times 8 is {value}%",
                one=one,
                two=two,
                sum=one + two,
                value=self.result,
            )
        self.said.emit(line)
        self._want(self.result)
        self.update()

    def stopped(self) -> None:
        if self.rolling:
            self.finish()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.position().x() < 270:
            self.roll()

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        # the felt
        p.setBrush(QColor("#1f6b45"))
        p.setPen(QPen(QColor("#6b4423"), 6))
        p.drawRoundedRect(QRectF(14, 14, 250, 196), 18, 18)
        for index, (face, angle) in enumerate(zip(self.faces, self.angles, strict=True)):
            self._die(p, QPointF(82 + index * 112, 112 + (index * 2 - 1) * 10), face, angle)
        p.setPen(QColor(theme.MUTED))
        p.setFont(pixel_font(self, 13))
        p.drawText(QRectF(280, 28, 170, 20), Qt.AlignmentFlag.AlignHCenter, t("Sum × 8"))
        p.setPen(QColor(theme.ACCENT))
        p.setFont(pixel_font(self, 50, QFont.Weight.Black))
        shown = "…" if self.result is None else f"{self.result}%"
        p.drawText(QRectF(280, 52, 170, 80), Qt.AlignmentFlag.AlignCenter, shown)
        p.end()

    def _die(self, p: QPainter, center: QPointF, face: int, angle: float) -> None:
        size = 66.0
        p.save()
        p.translate(center)
        p.rotate(angle)
        p.setBrush(tint("#000000", 70))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(-size / 2 + 4, -size / 2 + 6, size, size), 13, 13)
        p.setBrush(QColor("#fbfaf6"))
        p.setPen(QPen(QColor("#c9c3b5"), 1.5))
        p.drawRoundedRect(QRectF(-size / 2, -size / 2, size, size), 13, 13)
        p.setBrush(QColor(theme.RED) if face == 1 else QColor("#1b1b1f"))
        p.setPen(Qt.PenStyle.NoPen)
        step = size * 0.27
        spots = {
            1: [(0, 0)],
            2: [(-1, -1), (1, 1)],
            3: [(-1, -1), (0, 0), (1, 1)],
            4: [(-1, -1), (1, -1), (-1, 1), (1, 1)],
            5: [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)],
            6: [(-1, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (1, 1)],
        }[face]
        radius = 8.5 if face == 1 else 6.0
        for sx, sy in spots:
            p.drawEllipse(QPointF(sx * step, sy * step), radius, radius)
        p.restore()


# ----- 10. slot machine -----

SLOT_DIGITS = tuple(range(10))
# The third reel changes what the first two make.
SLOT_BONUS = ("🍒", "🍒", "🍒", "🍋", "🍋", "⭐", "⭐", "💎")
SLOT_SPIN_SECONDS = (0.9, 1.3, 1.8)  # each reel stops later than the one before


def slot_value(tens: int, units: int, bonus: str) -> int:
    """What the reels make: the first two are the number; 🍋 −10, ⭐ +10, 💎 is 100."""
    value = tens * 10 + units
    if bonus == "💎":
        return 100
    if bonus == "🍋":
        value -= 10
    elif bonus == "⭐":
        value += 10
    return max(0, min(100, value))


class Slots(Gadget):
    NAME = "slots"
    BODY = QRectF(40, 12, 300, 204)
    REEL_W = 78.0
    REEL_H = 100.0
    TOP = 48.0
    PIVOT = QPointF(360, 120)  # where the lever turns
    ARM = 80.0

    def __init__(self, seed: int | None = None) -> None:
        super().__init__()
        self.random = random.Random(seed)
        self.shown: list[str] = ["7", "2", "🍒"]
        self.stops = [0.0, 0.0, 0.0]
        self.result: int | None = None
        self.lever = 0.0  # 0 up … 1 pulled down
        self._grip: float | None = None
        self._timer = QTimer(self)
        self._timer.setInterval(55)
        self._timer.timeout.connect(self._whirr)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def hint(self) -> str:
        return t("Pull the lever. The first two reels are the number; 🍋 −10, ⭐ +10, 💎 is 100.")

    def _reel_left(self, index: int) -> float:
        reels = 3 * self.REEL_W + 2 * 10
        return self.BODY.center().x() - reels / 2 + index * (self.REEL_W + 10)

    def lever_rect(self) -> QRectF:
        return QRectF(self.BODY.right(), 14, GADGET_W - self.BODY.right(), 202)

    def knob(self) -> QPointF:
        """The lever's red ball: up at rest, down when pulled."""
        angle = math.radians(15 + 150 * self.lever)
        return QPointF(
            self.PIVOT.x() + self.ARM * math.sin(angle),
            self.PIVOT.y() - self.ARM * math.cos(angle),
        )

    @property
    def spinning(self) -> bool:
        return self._timer.isActive()

    def pull(self) -> None:
        if self.spinning:
            return
        now = time.monotonic()
        self.stops = [now + seconds for seconds in SLOT_SPIN_SECONDS]
        self.result = None
        self._timer.start()
        self.said.emit(t("Brrrrr…"))

    def _symbol(self, index: int) -> str:
        if index < 2:
            return str(self.random.choice(SLOT_DIGITS))
        return self.random.choice(SLOT_BONUS)

    def _whirr(self) -> None:
        now = time.monotonic()
        for index, stop in enumerate(self.stops):
            if now < stop:
                self.shown[index] = self._symbol(index)
        if self.lever > 0 and self._grip is None:
            self.lever = max(0.0, self.lever - 0.25)  # the lever springs back up
        if now >= self.stops[-1]:
            self.finish()
        self.update()

    def finish(self) -> None:
        """All the reels stop (now, if they were still turning)."""
        now = time.monotonic()
        for index, stop in enumerate(self.stops):
            if now < stop:
                self.shown[index] = self._symbol(index)
        self._timer.stop()
        self.lever = 0.0
        tens, units, bonus = int(self.shown[0]), int(self.shown[1]), self.shown[2]
        self.result = slot_value(tens, units, bonus)
        if bonus == "💎":
            self.said.emit(t("Jackpot! 💎 means 100%"))
        elif tens == units:
            self.said.emit(t("A pair! {value}%", value=self.result))
        else:
            self.said.emit(t("The reels say {value}%", value=self.result))
        self._want(self.result)
        self.update()

    def stopped(self) -> None:
        if self.spinning:
            self.finish()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if self.lever_rect().contains(event.position()) and not self.spinning:
            self._grip = event.position().y()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._grip is not None:
            self.lever = max(0.0, min(1.0, (event.position().y() - self._grip) / 110))
            self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        pulled = self._grip is not None and self.lever > 0.6
        clicked = self._grip is not None and self.lever < 0.1
        self._grip = None
        if pulled or clicked:
            self.lever = max(self.lever, 0.8)
            self.pull()
        else:
            self.lever = 0.0
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        body = self.BODY
        # the machine
        p.setBrush(QColor(theme.RED))
        p.setPen(QPen(QColor("#7a1d1d"), 3))
        p.drawRoundedRect(body, 22, 22)
        # the lever: a box on the right side, an arm turning around its pin, a red ball
        p.setBrush(QColor("#8a8a8a"))
        p.setPen(QPen(QColor("#4a4a4a"), 2))
        p.drawRoundedRect(QRectF(body.right() - 4, self.PIVOT.y() - 24, 32, 48), 8, 8)
        knob = self.knob()
        p.setPen(QPen(QColor("#c8c8c8"), 7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(self.PIVOT, knob)
        p.setBrush(QColor("#4a4a4a"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(self.PIVOT, 6, 6)
        ball = QRadialGradient(knob - QPointF(4, 4), 16)
        ball.setColorAt(0, QColor("#ff8a80"))
        ball.setColorAt(1, QColor("#c62828"))
        p.setBrush(QBrush(ball))
        p.setPen(QPen(QColor("#7a1d1d"), 1.5))
        p.drawEllipse(knob, 14, 14)
        p.setPen(QColor("#ffe082"))
        p.setFont(pixel_font(self, 16, QFont.Weight.Black))
        p.drawText(
            QRectF(body.left(), body.top() + 6, body.width(), 26),
            Qt.AlignmentFlag.AlignCenter,
            "7 7 7",
        )
        window = QRectF(
            self._reel_left(0) - 8, self.TOP - 8, 3 * self.REEL_W + 2 * 10 + 16, self.REEL_H + 16
        )
        p.setBrush(QColor("#2a0d0d"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(window, 12, 12)
        for index in range(3):
            reel = QRectF(self._reel_left(index), self.TOP, self.REEL_W, self.REEL_H)
            gradient = QLinearGradient(reel.topLeft(), reel.bottomLeft())
            gradient.setColorAt(0, QColor("#bdbdbd"))
            gradient.setColorAt(0.5, QColor("#ffffff"))
            gradient.setColorAt(1, QColor("#bdbdbd"))
            p.setBrush(QBrush(gradient))
            p.setPen(QPen(QColor("#1b1b1f"), 1.5))
            p.drawRoundedRect(reel, 8, 8)
            if index < 2:
                p.setPen(QColor("#1b1b1f"))
                p.setFont(pixel_font(self, 52, QFont.Weight.Black))
                p.drawText(reel, Qt.AlignmentFlag.AlignCenter, self.shown[index])
            else:
                slot_symbol(p, reel.center(), self.shown[index], 30)
        # arrows on the payline, outside the reels
        p.setBrush(QColor("#ffe082"))
        p.setPen(Qt.PenStyle.NoPen)
        middle = self.TOP + self.REEL_H / 2
        for x, way in ((window.left() - 2, 1), (window.right() + 2, -1)):
            p.drawPolygon(
                QPolygonF(
                    [QPointF(x, middle - 7), QPointF(x + 9 * way, middle), QPointF(x, middle + 7)]
                )
            )
        p.setPen(QColor("#ffffff"))
        p.setFont(pixel_font(self, 22, QFont.Weight.Black))
        shown = "…" if self.result is None else f"{self.result}%"
        p.drawText(
            QRectF(
                body.left(), window.bottom() + 4, body.width(), body.bottom() - window.bottom() - 8
            ),
            Qt.AlignmentFlag.AlignCenter,
            shown,
        )
        p.end()


def slot_symbol(p: QPainter, center: QPointF, symbol: str, size: float) -> None:
    """The third reel's pictures, drawn (an emoji looks different on every computer)."""
    p.save()
    p.translate(center)
    if symbol == "🍒":
        p.setPen(QPen(QColor("#2e7d32"), 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.setBrush(Qt.BrushStyle.NoBrush)
        stems = QPainterPath(QPointF(-size * 0.35, size * 0.25))
        stems.quadTo(QPointF(-size * 0.2, -size * 0.5), QPointF(size * 0.15, -size * 0.75))
        stems.moveTo(QPointF(size * 0.35, size * 0.15))
        stems.quadTo(QPointF(size * 0.3, -size * 0.4), QPointF(size * 0.15, -size * 0.75))
        p.drawPath(stems)
        p.setBrush(QColor("#d32f2f"))
        p.setPen(QPen(QColor("#7f0000"), 1.5))
        p.drawEllipse(QPointF(-size * 0.35, size * 0.4), size * 0.33, size * 0.33)
        p.drawEllipse(QPointF(size * 0.35, size * 0.3), size * 0.33, size * 0.33)
    elif symbol == "🍋":
        p.rotate(-25)
        p.setBrush(QColor("#fdd835"))
        p.setPen(QPen(QColor("#c49000"), 2))
        p.drawEllipse(QPointF(0, 0), size * 0.75, size * 0.5)
        p.drawEllipse(QPointF(size * 0.78, 0), size * 0.12, size * 0.1)
    elif symbol == "⭐":
        points = []
        for corner in range(10):
            radius = size * (0.75 if corner % 2 == 0 else 0.32)
            angle = math.radians(-90 + corner * 36)
            points.append(QPointF(radius * math.cos(angle), radius * math.sin(angle)))
        p.setBrush(QColor("#ffc107"))
        p.setPen(QPen(QColor("#b26a00"), 2))
        p.drawPolygon(QPolygonF(points))
    else:  # 💎
        w = size * 0.75
        top = [
            QPointF(-w, -size * 0.2),
            QPointF(-w * 0.5, -size * 0.55),
            QPointF(w * 0.5, -size * 0.55),
        ]
        gem = QPolygonF([*top, QPointF(w, -size * 0.2), QPointF(0, size * 0.75)])
        p.setBrush(QColor("#4fc3f7"))
        p.setPen(QPen(QColor("#01579b"), 2))
        p.drawPolygon(gem)
        p.setPen(QPen(QColor("#01579b"), 1.2))
        p.drawLine(QPointF(-w, -size * 0.2), QPointF(w, -size * 0.2))
        p.drawLine(QPointF(-w * 0.5, -size * 0.55), QPointF(0, size * 0.75))
        p.drawLine(QPointF(w * 0.5, -size * 0.55), QPointF(0, size * 0.75))
    p.restore()


# ----- 11. scales -----

SCALE_WEIGHTS = (50, 20, 20, 10, 5, 2, 2, 1)  # one of each chip (the 20 and the 2 twice)
SCALE_SETTLE_MS = 1200  # the volume is weighed this long after the last change


class Scales(Gadget):
    NAME = "scales"
    CHIP_Y = 176.0

    def __init__(self) -> None:
        super().__init__()
        self.on_pan: list[int] = []  # places in SCALE_WEIGHTS
        self.tilt = 0.0  # what is drawn (follows the weight)
        self._weigh = QTimer(self)
        self._weigh.setSingleShot(True)
        self._weigh.setInterval(SCALE_SETTLE_MS)
        self._weigh.timeout.connect(self.weigh)
        self._swing = QTimer(self)
        self._swing.setInterval(FRAME_MS)
        self._swing.timeout.connect(self._settle)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def hint(self) -> str:
        return t(
            "Put weights on the pan: the volume is what they weigh. Click one again to take it off."
        )

    @property
    def weight(self) -> int:
        return sum(SCALE_WEIGHTS[place] for place in self.on_pan)

    def chip_rect(self, place: int) -> QRectF:
        width = 46.0
        gap = (GADGET_W - 20 - width * len(SCALE_WEIGHTS)) / (len(SCALE_WEIGHTS) - 1)
        return QRectF(10 + place * (width + gap), self.CHIP_Y, width, 40)

    def toggle(self, place: int) -> None:
        if place in self.on_pan:
            self.on_pan.remove(place)
        else:
            self.on_pan.append(place)
        self.said.emit(t("On the pan: {weight} kg. Weighing…", weight=self.weight))
        self._weigh.start()
        self._swing.start()
        self.update()

    def weigh(self) -> None:
        self._weigh.stop()
        weight = self.weight
        if weight > 100:
            self.said.emit(t("{weight} kg! The scales go off the scale: 100%", weight=weight))
        else:
            self.said.emit(t("It weighs {weight} kg: volume {weight}%", weight=weight))
        self._want(weight)

    def stopped(self) -> None:
        if self._weigh.isActive():
            self.weigh()

    def _settle(self) -> None:
        aim = min(1.0, self.weight / 100)
        self.tilt += (aim - self.tilt) * 0.18
        if abs(aim - self.tilt) < 0.002:
            self.tilt = aim
            self._swing.stop()
        self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        point = event.position()
        for place in range(len(SCALE_WEIGHTS)):
            if self.chip_rect(place).contains(point):
                self.toggle(place)
                return
        for place, rect in self._pan_chips():
            if rect.contains(point):
                self.toggle(place)
                return

    def _beam(self) -> tuple[QPointF, QPointF]:
        pivot = QPointF(GADGET_W / 2, 40)
        angle = math.radians(-14 + 28 * self.tilt)  # the loaded (left) pan sinks
        reach = 140.0
        left = QPointF(pivot.x() - reach * math.cos(angle), pivot.y() + reach * math.sin(angle))
        right = QPointF(pivot.x() + reach * math.cos(angle), pivot.y() - reach * math.sin(angle))
        return left, right

    def _pan_chips(self) -> list[tuple[int, QRectF]]:
        left, _right = self._beam()
        chips = []
        x = left.x() - 52
        for index, place in enumerate(self.on_pan):
            weight = SCALE_WEIGHTS[place]
            width = 14 + min(weight, 50) * 0.5
            height = 10 + min(weight, 50) * 0.3
            row = index // 4
            if index % 4 == 0:
                x = left.x() - 52
            rect = QRectF(x, left.y() + 58 - height - row * 22, width, height)
            chips.append((place, rect))
            x += width + 3
        return chips

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        metal = QColor("#c9a227")
        dark = QColor("#7a5c12")
        pivot = QPointF(GADGET_W / 2, 40)
        # the stand
        p.setPen(QPen(dark, 6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(pivot, QPointF(pivot.x(), 150))
        p.setBrush(metal)
        p.setPen(QPen(dark, 2))
        p.drawRoundedRect(QRectF(pivot.x() - 40, 146, 80, 12), 5, 5)
        left, right = self._beam()
        p.setPen(QPen(metal, 7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(left, right)
        p.setBrush(metal)
        p.setPen(QPen(dark, 2))
        p.drawEllipse(pivot, 8, 8)
        # the needle and its dial
        p.setPen(QColor(theme.MUTED))
        p.setFont(pixel_font(self, 11))
        for share, label in ((0.0, "0"), (0.5, "50"), (1.0, "100")):
            angle = math.radians(-90 - 40 + 80 * share)
            spot = QPointF(pivot.x() + 44 * math.cos(angle), pivot.y() + 44 * math.sin(angle) + 10)
            p.drawText(
                QRectF(spot.x() - 14, spot.y() - 8, 28, 14), Qt.AlignmentFlag.AlignCenter, label
            )
        needle = math.radians(-90 - 40 + 80 * self.tilt)
        p.setPen(QPen(QColor(theme.RED), 2.5))
        p.drawLine(
            pivot, QPointF(pivot.x() + 26 * math.cos(needle), pivot.y() + 26 * math.sin(needle))
        )
        # the pans
        for end in (left, right):
            p.setPen(QPen(dark, 1.5))
            p.drawLine(end, QPointF(end.x() - 56, end.y() + 56))
            p.drawLine(end, QPointF(end.x() + 56, end.y() + 56))
            p.setBrush(metal)
            pan = QPainterPath()
            pan.moveTo(end.x() - 62, end.y() + 56)
            pan.quadTo(end.x(), end.y() + 80, end.x() + 62, end.y() + 56)
            pan.closeSubpath()
            p.drawPath(pan)
        for place, rect in self._pan_chips():
            self._chip(p, rect, SCALE_WEIGHTS[place], small=True)
        for place, weight in enumerate(SCALE_WEIGHTS):
            rect = self.chip_rect(place)
            if place in self.on_pan:
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QPen(blend(theme.BG_CARD, theme.TEXT, 0.25), 1.5, Qt.PenStyle.DashLine))
                p.drawRoundedRect(rect, 8, 8)
            else:
                self._chip(p, rect, weight)
        p.setPen(QColor(theme.ACCENT))
        p.setFont(pixel_font(self, 22, QFont.Weight.Black))
        p.drawText(
            QRectF(right.x() - 70, right.y() + 8, 140, 40),
            Qt.AlignmentFlag.AlignCenter,
            t("{weight} kg", weight=self.weight),
        )
        p.end()

    def _chip(self, p: QPainter, rect: QRectF, weight: int, *, small: bool = False) -> None:
        gradient = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        gradient.setColorAt(0, QColor("#8a8f98"))
        gradient.setColorAt(1, QColor("#4b4f57"))
        p.setBrush(QBrush(gradient))
        p.setPen(QPen(QColor("#2b2e33"), 1))
        p.drawRoundedRect(rect, 5, 5)
        p.setPen(QColor("#ffffff"))
        p.setFont(pixel_font(self, 9 if small else 13, QFont.Weight.Bold))
        p.drawText(rect, Qt.AlignmentFlag.AlignCenter, str(weight) if small else f"{weight}")


# ----- 12. haggling -----


class Haggle(Gadget):
    """Ask the shopkeeper for a louder level; he gives in a little at a time."""

    NAME = "haggle"
    FIRST_SHARE = 0.3  # of the way to what you ask, in the first offer
    PUSH_SHARE = 0.45  # of what is left, each time you insist
    PATIENCE = 4  # how often he lets you insist
    TEMPER = 0.18  # the chance that insisting offends him

    def __init__(self, seed: int | None = None) -> None:
        super().__init__()
        self.random = random.Random(seed)
        self.ask = 100
        self.offer: int | None = None
        self.patience = self.PATIENCE
        layout = QVBoxLayout(self)
        layout.setContentsMargins(150, 8, 14, 8)
        layout.setSpacing(8)
        self.speech = QLabel()
        self.speech.setObjectName("labSpeech")
        self.speech.setWordWrap(True)
        self.speech.setMinimumHeight(64)
        layout.addWidget(self.speech)
        row = QHBoxLayout()
        row.setSpacing(6)
        self.less = QPushButton("−")
        self.more = QPushButton("+")
        for small in (self.less, self.more):
            small.setObjectName("labPlain")
            small.setFixedWidth(40)
            small.setCursor(Qt.CursorShape.PointingHandCursor)
        self.less.clicked.connect(lambda: self.set_ask(self.ask - 10))
        self.more.clicked.connect(lambda: self.set_ask(self.ask + 10))
        self.ask_button = QPushButton()
        self.ask_button.setObjectName("labAction")
        self.ask_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.ask_button.clicked.connect(self.propose)
        row.addWidget(self.less)
        row.addWidget(self.ask_button, stretch=1)
        row.addWidget(self.more)
        layout.addLayout(row)
        deal = QHBoxLayout()
        deal.setSpacing(6)
        self.accept_button = QPushButton()
        self.accept_button.setObjectName("labAction")
        self.accept_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.accept_button.clicked.connect(self.accept)
        self.push_button = QPushButton(t("A bit more!"))
        self.push_button.setObjectName("labPlain")
        self.push_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.push_button.clicked.connect(self.push)
        deal.addWidget(self.accept_button, stretch=1)
        deal.addWidget(self.push_button, stretch=1)
        layout.addLayout(deal)
        layout.addStretch(1)
        self._mood = "🧔"
        self.set_ask(100)
        self._say(t("Welcome! Volume, fresh today. How much would you like?"))

    def hint(self) -> str:
        return t("Ask for a level. Louder costs some haggling; quieter he gives away.")

    def _say(self, text: str) -> None:
        self.speech.setText(text)

    def set_ask(self, value: int) -> None:
        self.ask = max(0, min(100, value))
        self.ask_button.setText(t("I want {value}%", value=self.ask))
        self._show_deal()

    def _show_deal(self) -> None:
        dealing = self.offer is not None
        self.accept_button.setVisible(dealing)
        self.push_button.setVisible(dealing)
        if self.offer is not None:
            self.accept_button.setText(t("Deal at {value}%", value=self.offer))
        self.push_button.setEnabled(dealing and self.patience > 0 and self.offer != self.ask)

    def propose(self) -> None:
        current = self.volume
        if self.ask <= current:
            self.offer = None
            self._mood = "😊"
            self._say(t("Quieter? Take it, it's free: {value}%", value=self.ask))
            self.said.emit(t("Quieter costs nothing"))
            self._want(self.ask)
            self.volume = self.ask
        else:
            step = max(1, round((self.ask - current) * self.FIRST_SHARE))
            self.offer = min(self.ask, current + step)
            self.patience = self.PATIENCE
            self._mood = "🤨"
            self._say(
                t(
                    "{ask}%? Too much. I can do {offer}%, just for you.",
                    ask=self.ask,
                    offer=self.offer,
                )
            )
        self._show_deal()
        self.update()

    def push(self) -> None:
        if self.offer is None:
            return
        if self.patience <= 0 or self.random.random() < self.TEMPER:
            self.offer = max(self.volume, self.offer - 5)
            self.patience = 0
            self._mood = "😤"
            self._say(t("You insult me! Now it's {offer}%, take it or leave it.", offer=self.offer))
        else:
            self.patience -= 1
            left = self.ask - self.offer
            self.offer = min(self.ask, self.offer + max(1, round(left * self.PUSH_SHARE)))
            if self.offer >= self.ask:
                self._mood = "😩"
                self._say(t("Fine, fine! {offer}%, you are ruining me.", offer=self.offer))
            else:
                self._mood = "😒"
                self._say(
                    self.random.choice(
                        [
                            t("My children need to eat… {offer}%.", offer=self.offer),
                            t("Only because I like you: {offer}%.", offer=self.offer),
                            t("Hmm… {offer}%, and not a percent more.", offer=self.offer),
                        ]
                    )
                )
        self._show_deal()
        self.update()

    def accept(self) -> None:
        if self.offer is None:
            return
        value = self.offer
        self.offer = None
        self._mood = "🤝"
        self._say(t("Deal! {value}% is yours. Come again.", value=value))
        self.said.emit(t("Bought {value}%", value=value))
        self._want(value)
        self.volume = value
        self._show_deal()
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        # the stall
        p.setBrush(blend(theme.BG_CARD, "#c08a4a", 0.55))
        p.setPen(QPen(blend(theme.BG_CARD, "#6b4423", 0.7), 2))
        p.drawRoundedRect(QRectF(10, 150, 128, 64), 8, 8)
        stripe = 128 / 6
        for index in range(6):
            p.setBrush(QColor(theme.ACCENT) if index % 2 == 0 else QColor("#f4efe6"))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRect(QRectF(10 + index * stripe, 10, stripe + 0.5, 20))
        p.setPen(QColor(theme.TEXT))
        p.setFont(pixel_font(self, 64))
        p.drawText(QRectF(10, 40, 128, 100), Qt.AlignmentFlag.AlignCenter, self._mood)
        p.setPen(QColor("#ffffff"))
        p.setFont(pixel_font(self, 12, QFont.Weight.Bold))
        p.drawText(QRectF(10, 158, 128, 20), Qt.AlignmentFlag.AlignCenter, t("Volume shop"))
        p.setFont(pixel_font(self, 18, QFont.Weight.Black))
        p.drawText(QRectF(10, 180, 128, 28), Qt.AlignmentFlag.AlignCenter, f"{self.volume}%")
        p.end()
