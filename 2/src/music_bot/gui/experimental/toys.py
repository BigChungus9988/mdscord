"""The first odd ways to set the volume: roulette, catapult, binary, rotary dial, spirit
level and snake.
"""

from __future__ import annotations

import math
import random
import time
from collections import deque

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QKeyEvent,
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
    QPushButton,
)

from ...core.i18n import t
from .. import theme
from .gadget import FRAME_MS, GADGET_H, GADGET_W, Gadget, blend, pixel_font, tint

# ----- 1. roulette -----

ROULETTE = (0, 50, 10, 70, 30, 90, 20, 60, 40, 100, 5, 80)
ROULETTE_STEP = 360 / len(ROULETTE)


def roulette_value(angle: float) -> int:
    """The level under the pointer (at the top) once the wheel turned `angle` degrees."""
    index = int(((-angle) % 360) // ROULETTE_STEP) % len(ROULETTE)
    return ROULETTE[index]


class Roulette(Gadget):
    NAME = "roulette"

    def __init__(self, seed: int | None = None) -> None:
        super().__init__()
        self.random = random.Random(seed)
        self.angle = 0.0  # degrees, clockwise
        self.speed = 0.0  # degrees a second
        self.slowing = 0.0  # degrees a second, every second
        self.result: int | None = None
        self._last = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(FRAME_MS)
        self._timer.timeout.connect(self._turn)
        self.spin_button = QPushButton(t("Spin!"), self)
        self.spin_button.setObjectName("labAction")
        self.spin_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.spin_button.setGeometry(290, 150, 140, 40)
        self.spin_button.clicked.connect(self.spin)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def hint(self) -> str:
        return t("Spin the wheel: the volume is wherever it stops.")

    @property
    def spinning(self) -> bool:
        return self._timer.isActive()

    def spin(self) -> None:
        if self.spinning:
            return
        self.speed = self.random.uniform(760.0, 1300.0)
        self.slowing = self.random.uniform(360.0, 520.0)
        self.result = None
        self._last = time.monotonic()
        self._timer.start()
        self.said.emit(t("Spinning…"))

    def _turn(self) -> None:
        now = time.monotonic()
        dt = min(0.05, now - self._last)
        self._last = now
        self.advance(dt)

    def advance(self, dt: float) -> None:
        """Turn the wheel on by `dt` seconds."""
        self.angle = (self.angle + self.speed * dt) % 360
        self.speed -= self.slowing * dt
        if self.speed <= 0:
            self.speed = 0.0
            self._timer.stop()
            self.result = roulette_value(self.angle)
            self._want(self.result)
            self.said.emit(t("The wheel says {value}%", value=self.result))
        self.update()

    def stopped(self) -> None:
        # left while spinning: the wheel stops where it is now
        if self._timer.isActive():
            self.speed = 0.0
            self.advance(0.0)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if math.dist((event.position().x(), event.position().y()), (125, 115)) < 105:
            self.spin()

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        center = QPointF(125, 117)
        radius = 100.0
        p.save()
        p.translate(center)
        p.rotate(self.angle)
        for index, value in enumerate(ROULETTE):
            start = -90 + index * ROULETTE_STEP  # degrees clockwise from the right
            path = QPainterPath(QPointF(0, 0))
            path.arcTo(QRectF(-radius, -radius, 2 * radius, 2 * radius), -start, -ROULETTE_STEP)
            path.closeSubpath()
            fill = (
                QColor(theme.ACCENT) if index % 2 == 0 else blend(theme.BG_CARD, theme.TEXT, 0.12)
            )
            if value == 100:
                fill = QColor(theme.RED)
            elif value == 0:
                fill = QColor("#1b1b1f")
            p.setBrush(fill)
            p.setPen(QPen(tint(theme.BG_CARD), 2))
            p.drawPath(path)
            p.save()
            p.rotate(start + ROULETTE_STEP / 2 + 90)
            p.setPen(
                QColor("#ffffff") if index % 2 == 0 or value in (0, 100) else QColor(theme.TEXT)
            )
            p.setFont(pixel_font(self, 15, QFont.Weight.Bold))
            p.drawText(QRectF(-20, -radius + 6, 40, 22), Qt.AlignmentFlag.AlignCenter, str(value))
            p.restore()
        p.setBrush(tint(theme.BG_CARD))
        p.setPen(QPen(QColor(theme.ACCENT), 3))
        p.drawEllipse(QPointF(0, 0), 20, 20)
        p.restore()
        p.setPen(QColor(theme.TEXT))
        p.setFont(pixel_font(self, 18))
        p.drawText(
            QRectF(center.x() - 20, center.y() - 20, 40, 40), Qt.AlignmentFlag.AlignCenter, "🎰"
        )
        # the pointer
        p.setBrush(QColor(theme.AMBER))
        p.setPen(QPen(QColor("#000000"), 1.2))
        p.drawPolygon(
            QPolygonF(
                [
                    QPointF(center.x() - 11, 4),
                    QPointF(center.x() + 11, 4),
                    QPointF(center.x(), 26),
                ]
            )
        )
        # the result
        p.setPen(QColor(theme.MUTED))
        p.setFont(pixel_font(self, 13))
        p.drawText(QRectF(250, 28, 200, 20), Qt.AlignmentFlag.AlignHCenter, t("It landed on"))
        p.setPen(QColor(theme.ACCENT))
        p.setFont(pixel_font(self, 54, QFont.Weight.Black))
        shown = "…" if self.result is None else f"{self.result}%"
        if self.spinning:
            shown = f"{roulette_value(self.angle)}"
        p.drawText(QRectF(250, 52, 200, 80), Qt.AlignmentFlag.AlignCenter, shown)
        p.end()


# ----- 2. catapult -----

CATAPULT_POWER = 8.8  # the launch speed (pixels a second) for each pixel of pull
CATAPULT_PULL = 72.0  # the longest pull
CATAPULT_GRAVITY = 900.0


def fly(
    start: QPointF, velocity: QPointF, wind: float, ground: float, step: float = 1 / 120
) -> list[QPointF]:
    """The stone's path from `start` until it reaches the ground (y = ground)."""
    x, y = start.x(), start.y()
    vx, vy = velocity.x(), velocity.y()
    path = [QPointF(x, y)]
    for _ in range(2400):
        vx += wind * step
        vy += CATAPULT_GRAVITY * step
        x += vx * step
        y += vy * step
        if y >= ground:
            # the point where it touches the ground
            last = path[-1]
            share = (ground - last.y()) / max(1e-6, y - last.y())
            path.append(QPointF(last.x() + (x - last.x()) * share, ground))
            break
        path.append(QPointF(x, y))
    return path


class Catapult(Gadget):
    NAME = "catapult"
    GROUND = GADGET_H - 40
    FORK = QPointF(52, GADGET_H - 40 - 62)
    SCALE = (96.0, GADGET_W - 26.0)  # where 0% and 100% are on the ground

    def __init__(self, seed: int | None = None) -> None:
        super().__init__()
        self.random = random.Random(seed)
        self.wind = self.random.uniform(-70, 70)
        self.pull: QPointF | None = None  # how far the stone is pulled from the fork
        self.path: list[QPointF] = []
        self.shown = 0  # how much of the path is drawn
        self.landed: int | None = None
        self._timer = QTimer(self)
        self._timer.setInterval(FRAME_MS)
        self._timer.timeout.connect(self._fly_on)
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def hint(self) -> str:
        return t("Pull the stone back and let go: the volume is where it lands.")

    def stone(self) -> QPointF:
        if self.pull is not None:
            return self.FORK + self.pull
        if self.path and self.shown < len(self.path):
            return self.path[self.shown]
        return QPointF(self.FORK)

    def value_at(self, x: float) -> int:
        left, right = self.SCALE
        return round(max(0.0, min(1.0, (x - left) / (right - left))) * 100)

    def launch(self, pull: QPointF) -> None:
        """Let go of the stone pulled by `pull` (from the fork)."""
        length = math.hypot(pull.x(), pull.y())
        if length < 8:
            self.pull = None
            self.update()
            return
        if length > CATAPULT_PULL:
            pull = pull * (CATAPULT_PULL / length)
        velocity = QPointF(-pull.x() * CATAPULT_POWER, -pull.y() * CATAPULT_POWER)
        self.path = fly(QPointF(self.FORK), velocity, self.wind, self.GROUND)
        self.shown = 0
        self.pull = None
        self.landed = None
        self._timer.start()
        self.said.emit(t("Wheee…"))

    def finish(self) -> None:
        """Land at once (the flight is only for the eyes)."""
        self.shown = len(self.path)
        self._land()

    def _fly_on(self) -> None:
        self.shown += 2  # the path has 120 points a second; the screen shows 60
        if self.shown >= len(self.path):
            self._land()
        self.update()

    def _land(self) -> None:
        self._timer.stop()
        if not self.path:
            return
        x = self.path[-1].x()
        self.landed = self.value_at(x)
        left, right = self.SCALE
        if x > right:
            self.said.emit(t("Over the edge! That's 100%"))
        elif x < left:
            self.said.emit(t("It fell at your feet: 0%"))
        else:
            self.said.emit(t("It landed at {value}%", value=self.landed))
        self._want(self.landed)
        self.wind = self.random.uniform(-70, 70)
        self.update()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if self._timer.isActive():
            return
        point = event.position()
        if math.dist((point.x(), point.y()), (self.stone().x(), self.stone().y())) < 26:
            self.pull = point - self.FORK
            self.path = []
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            self.update()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self.pull is None:
            return
        pull = event.position() - self.FORK
        length = math.hypot(pull.x(), pull.y())
        if length > CATAPULT_PULL:
            pull = pull * (CATAPULT_PULL / length)
        self.pull = pull
        self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        if self.pull is not None:
            self.launch(self.pull)

    def stopped(self) -> None:
        if self._timer.isActive():
            self.finish()

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        ground = self.GROUND
        left, right = self.SCALE
        # the ground and its marks
        p.setPen(QPen(QColor(theme.BORDER), 2))
        p.drawLine(QPointF(10, ground), QPointF(GADGET_W - 6, ground))
        p.setFont(pixel_font(self, 11))
        for mark in range(0, 101, 10):
            x = left + (right - left) * mark / 100
            p.setPen(QPen(QColor(theme.MUTED), 1.5))
            p.drawLine(QPointF(x, ground), QPointF(x, ground + (8 if mark % 50 == 0 else 5)))
            if mark % 20 == 0 or mark == 100:
                p.drawText(
                    QRectF(x - 16, ground + 9, 32, 16), Qt.AlignmentFlag.AlignCenter, str(mark)
                )
        # the wind
        p.setPen(QColor(theme.MUTED))
        arrow = "→" if self.wind >= 0 else "←"
        p.drawText(
            QRectF(GADGET_W - 170, 4, 160, 18),
            Qt.AlignmentFlag.AlignRight,
            t("Wind {arrow} {force}", arrow=arrow, force=round(abs(self.wind) / 20)),
        )
        # the slingshot
        wood = QColor("#8b5a2b")
        fork = self.FORK
        p.setPen(QPen(wood, 7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(fork.x(), ground), QPointF(fork.x(), fork.y() + 22))
        tips = (QPointF(fork.x() - 16, fork.y() - 6), QPointF(fork.x() + 16, fork.y() - 6))
        for tip in tips:
            p.drawLine(QPointF(fork.x(), fork.y() + 22), tip)
        stone = self.stone()
        flying = self._timer.isActive()
        band = QPen(QColor("#d14b3a"), 3)
        p.setPen(band)
        if not flying:
            for tip in tips:
                p.drawLine(tip, stone)
        # the trail
        if self.path:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(tint(theme.ACCENT, 150))
            for point in self.path[: self.shown : 6]:
                p.drawEllipse(point, 2.2, 2.2)
        # the stone: a note
        p.setBrush(QColor(theme.ACCENT))
        p.setPen(QPen(QColor("#ffffff"), 2))
        p.drawEllipse(stone, 12, 12)
        p.setPen(QColor("#ffffff"))
        p.setFont(pixel_font(self, 14, QFont.Weight.Bold))
        p.drawText(
            QRectF(stone.x() - 12, stone.y() - 12, 24, 24), Qt.AlignmentFlag.AlignCenter, "♪"
        )
        # where it landed
        if self.landed is not None and self.path:
            x = max(10.0, min(GADGET_W - 10.0, self.path[-1].x()))
            p.setPen(QPen(QColor(theme.TEXT), 2))
            p.drawLine(QPointF(x, ground), QPointF(x, ground - 34))
            p.setBrush(QColor(theme.RED))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawPolygon(
                QPolygonF(
                    [QPointF(x, ground - 34), QPointF(x + 18, ground - 28), QPointF(x, ground - 22)]
                )
            )
            p.setPen(QColor(theme.TEXT))
            p.setFont(pixel_font(self, 16, QFont.Weight.Bold))
            box = QRectF(min(x + 4, GADGET_W - 70), ground - 58, 66, 20)
            p.drawText(box, Qt.AlignmentFlag.AlignLeft, f"{self.landed}%")
        p.end()


# ----- 3. binary -----

BITS = (64, 32, 16, 8, 4, 2, 1)


def bits_of(value: int) -> str:
    return format(max(0, min(127, value)), "07b")


class Binary(Gadget):
    NAME = "binary"
    TOGGLE_W = 50
    GAP = 10

    def __init__(self) -> None:
        super().__init__()
        self.value = 100
        self._touched = 0.0  # when a bit was last flipped here
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def hint(self) -> str:
        return t("Flip the bits: the volume is the number they make (1011010 = 90).")

    def show_volume(self, value: int) -> None:
        super().show_volume(value)
        if time.monotonic() - self._touched > 3:
            self.value = value

    def _left(self) -> float:
        return (GADGET_W - len(BITS) * self.TOGGLE_W - (len(BITS) - 1) * self.GAP) / 2

    def toggle_rect(self, index: int) -> QRectF:
        return QRectF(self._left() + index * (self.TOGGLE_W + self.GAP), 34, self.TOGGLE_W, 96)

    def flip(self, index: int) -> None:
        self.value ^= BITS[index]
        self._touched = time.monotonic()
        if self.value > 100:
            self.said.emit(
                t(
                    "Overflow! {bits} is {value}, so it stops at 100",
                    bits=bits_of(self.value),
                    value=self.value,
                )
            )
            self._want(100)
        else:
            self.said.emit(f"{bits_of(self.value)}₂ = {self.value}%")
            self._want(self.value)
        self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        for index in range(len(BITS)):
            if self.toggle_rect(index).contains(event.position()):
                self.flip(index)
                return

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        for index, weight in enumerate(BITS):
            rect = self.toggle_rect(index)
            on = bool(self.value & weight)
            p.setPen(QColor(theme.MUTED))
            p.setFont(pixel_font(self, 13, QFont.Weight.Bold))
            p.drawText(
                QRectF(rect.x(), 8, rect.width(), 20), Qt.AlignmentFlag.AlignCenter, str(weight)
            )
            p.setPen(QPen(QColor(theme.BORDER), 2))
            p.setBrush(blend(theme.BG_CARD, "#000000", 0.25))
            p.drawRoundedRect(rect, 12, 12)
            # the lamp
            lamp = QPointF(rect.center().x(), rect.y() + 14)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(theme.GREEN) if on else tint(theme.MUTED, 90))
            p.drawEllipse(lamp, 5, 5)
            # the lever: up for 1
            knob = QRectF(rect.x() + 7, rect.y() + (28 if on else 56), rect.width() - 14, 34)
            gradient = QLinearGradient(knob.topLeft(), knob.bottomLeft())
            top = QColor(theme.ACCENT) if on else blend(theme.BG_CARD, theme.TEXT, 0.35)
            gradient.setColorAt(0, top.lighter(130))
            gradient.setColorAt(1, top.darker(120))
            p.setBrush(QBrush(gradient))
            p.drawRoundedRect(knob, 8, 8)
            p.setPen(QColor("#ffffff") if on else QColor(theme.TEXT))
            p.setFont(pixel_font(self, 18, QFont.Weight.Black))
            p.drawText(knob, Qt.AlignmentFlag.AlignCenter, "1" if on else "0")
        shown = min(self.value, 100)
        p.setPen(QColor(theme.TEXT))
        p.setFont(pixel_font(self, 30, QFont.Weight.Bold))
        text = f"{bits_of(self.value)}₂ = {self.value}"
        p.drawText(QRectF(0, 146, GADGET_W, 44), Qt.AlignmentFlag.AlignCenter, text)
        p.setPen(QColor(theme.MUTED))
        p.setFont(pixel_font(self, 13))
        line = t("Volume {value}%", value=shown)
        if self.value > 100:
            line = t("More than 100: it stays at 100%")
        p.drawText(QRectF(0, 192, GADGET_W, 22), Qt.AlignmentFlag.AlignCenter, line)
        p.end()


# ----- 4. rotary dial -----

DIAL_STOP = 60.0  # degrees clockwise from the right: the finger stop, lower right
DIAL_FIRST = 40.0  # how far the 1 turns to reach the stop
DIAL_STEP = 30.0  # each next digit one hole further
DIAL_RETURN = 420.0  # degrees a second, back to rest
DIAL_COMMIT_MS = 1500  # the number counts once nothing more was dialed for this long


def dial_need(digit: int) -> float:
    """How far a digit's hole turns to reach the stop (the 0 is the tenth hole)."""
    hole = 10 if digit == 0 else digit
    return DIAL_FIRST + (hole - 1) * DIAL_STEP


def dial_rest_angle(digit: int) -> float:
    return DIAL_STOP - dial_need(digit)


def dial_number(digits: list[int]) -> int:
    """The level a dialed number makes (more than 100 stays 100)."""
    if not digits:
        return 0
    return min(100, int("".join(str(digit) for digit in digits)))


class Dial(Gadget):
    NAME = "dial"
    CENTER = QPointF(130, 115)
    RADIUS = 104.0
    HOLES = 76.0  # the holes' circle
    HOLE = 15.0

    def __init__(self) -> None:
        super().__init__()
        self.turned = 0.0  # degrees clockwise from rest
        self.held: int | None = None  # the digit whose hole the finger is in
        self._grip = 0.0  # the pointer's last angle
        self.digits: list[int] = []
        self._returning = QTimer(self)
        self._returning.setInterval(FRAME_MS)
        self._returning.timeout.connect(self._return_on)
        self._commit = QTimer(self)
        self._commit.setSingleShot(True)
        self._commit.setInterval(DIAL_COMMIT_MS)
        self._commit.timeout.connect(self.commit)
        self._last = 0.0

    def hint(self) -> str:
        return t(
            "Put a finger in a hole and turn it clockwise to the stop. "
            "Dial the volume digit by digit."
        )

    def _angle(self, point: QPointF) -> float:
        return math.degrees(math.atan2(point.y() - self.CENTER.y(), point.x() - self.CENTER.x()))

    def hole_center(self, digit: int) -> QPointF:
        angle = math.radians(dial_rest_angle(digit) + self.turned)
        return QPointF(
            self.CENTER.x() + self.HOLES * math.cos(angle),
            self.CENTER.y() + self.HOLES * math.sin(angle),
        )

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if self._returning.isActive():
            return
        point = event.position()
        for digit in range(10):
            center = self.hole_center(digit)
            if math.dist((point.x(), point.y()), (center.x(), center.y())) <= self.HOLE + 2:
                self.held = digit
                self._grip = self._angle(point)
                self._commit.stop()
                return
        self.said.emit(t("Put a finger in a hole and turn it clockwise to the stop."))

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self.held is None:
            return
        angle = self._angle(event.position())
        step = (angle - self._grip + 180) % 360 - 180
        self._grip = angle
        self.turned = max(0.0, min(dial_need(self.held), self.turned + step))
        self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self.let_go()

    def turn(self, digit: int) -> None:
        """Turn a digit's hole all the way to the stop (as a finger would)."""
        self.held = digit
        self.turned = dial_need(digit)

    def let_go(self) -> None:
        digit = self.held
        self.held = None
        if digit is None:
            return
        if self.turned >= dial_need(digit) - 4:
            self.digits.append(digit)
            self.said.emit(t("Dialed: {number}", number="".join(map(str, self.digits))))
            if len(self.digits) >= 3:
                self.commit()
            else:
                self._commit.start()
        elif self.turned > 6:
            self.said.emit(t("All the way to the stop, please"))
            if self.digits:
                self._commit.start()
        self._last = time.monotonic()
        self._returning.start()
        self.update()

    def _return_on(self) -> None:
        now = time.monotonic()
        dt = min(0.05, now - self._last)
        self._last = now
        self.turned = max(0.0, self.turned - DIAL_RETURN * dt)
        if self.turned <= 0:
            self._returning.stop()
        self.update()

    def commit(self) -> None:
        self._commit.stop()
        if not self.digits:
            return
        number = "".join(map(str, self.digits))
        value = dial_number(self.digits)
        self.digits = []
        if int(number) > 100:
            self.said.emit(t("No such number, {number}. Connecting you to 100%", number=number))
        else:
            self.said.emit(t("Calling {number}… volume {value}%", number=number, value=value))
        self._want(value)
        self.update()

    def stopped(self) -> None:
        if self.digits:
            self.commit()

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        c = self.CENTER
        # the plate, with the digits where the holes rest
        p.setPen(QPen(QColor(theme.BORDER), 2))
        p.setBrush(blend(theme.BG_CARD, "#ffffff", 0.08))
        p.drawEllipse(c, self.RADIUS, self.RADIUS)
        # the finger wheel (turns), its holes and digits
        body = QRadialGradient(c, self.RADIUS)
        body.setColorAt(0, blend("#20242c", theme.ACCENT, 0.15))
        body.setColorAt(1, QColor("#101216"))
        p.setBrush(QBrush(body))
        p.setPen(QPen(QColor("#000000"), 1.5))
        p.drawEllipse(c, self.RADIUS - 6, self.RADIUS - 6)
        for digit in range(10):
            hole = self.hole_center(digit)
            held = digit == self.held
            p.setBrush(QColor(theme.ACCENT) if held else QColor("#f4f1e8"))
            p.setPen(QPen(QColor("#000000"), 1))
            p.drawEllipse(hole, self.HOLE, self.HOLE)
            p.setPen(QColor("#ffffff") if held else QColor("#1d1d1d"))
            p.setFont(pixel_font(self, 15, QFont.Weight.Bold))
            p.drawText(
                QRectF(hole.x() - 15, hole.y() - 15, 30, 30),
                Qt.AlignmentFlag.AlignCenter,
                str(digit),
            )
        p.setBrush(QColor("#f4f1e8"))
        p.drawEllipse(c, 34, 34)
        p.setPen(QColor("#1d1d1d"))
        p.setFont(pixel_font(self, 11, QFont.Weight.Bold))
        p.drawText(QRectF(c.x() - 34, c.y() - 34, 68, 68), Qt.AlignmentFlag.AlignCenter, "VOL\n☎")
        # the finger stop
        stop = math.radians(DIAL_STOP)
        inner = QPointF(
            c.x() + (self.HOLES - 4) * math.cos(stop), c.y() + (self.HOLES - 4) * math.sin(stop)
        )
        outer = QPointF(
            c.x() + (self.RADIUS + 10) * math.cos(stop), c.y() + (self.RADIUS + 10) * math.sin(stop)
        )
        p.setPen(QPen(QColor("#c0c4cc"), 6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(inner, outer)
        # the number so far
        p.setPen(QColor(theme.MUTED))
        p.setFont(pixel_font(self, 13))
        p.drawText(QRectF(260, 40, 190, 20), Qt.AlignmentFlag.AlignHCenter, t("Number"))
        p.setPen(QColor(theme.ACCENT))
        p.setFont(pixel_font(self, 44, QFont.Weight.Black))
        shown = "".join(map(str, self.digits)) or "–"
        p.drawText(QRectF(260, 64, 190, 70), Qt.AlignmentFlag.AlignCenter, shown)
        p.setPen(QColor(theme.MUTED))
        p.setFont(pixel_font(self, 12))
        p.drawText(
            QRectF(260, 140, 190, 60),
            Qt.AlignmentFlag.AlignHCenter | Qt.TextFlag.TextWordWrap,
            t("A pause after the last digit sends the number"),
        )
        p.end()


# ----- 5. spirit level -----

LEVEL_KICK = 0.0035  # how much a pixel of window movement pushes the bubble (share a second)
LEVEL_FRICTION = 2.2  # per second
LEVEL_BOUNCE = 0.35
LEVEL_SETTLED = 0.015  # slower than this (share a second): the bubble has stopped


class SpiritLevel(Gadget):
    NAME = "level"
    TUBE = QRectF(34, 74, GADGET_W - 68, 54)
    BUBBLE_W = 58.0

    def __init__(self) -> None:
        super().__init__()
        self.place = 1.0  # 0 (left) to 1 (right)
        self.speed = 0.0
        self.moved = False  # it rolled since its level was last sent
        self._last = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(FRAME_MS)
        self._timer.timeout.connect(self._roll_on)

    def hint(self) -> str:
        return t(
            "Shake this window (drag it by the title), or the main window: "
            "the volume is where the bubble stops."
        )

    def show_volume(self, value: int) -> None:
        super().show_volume(value)
        if not self._timer.isActive():
            self.place = value / 100

    def window_moved(self, dx: int, dy: int) -> None:
        # The liquid stays behind, so the bubble runs ahead of the move.
        self.speed += dx * LEVEL_KICK * 10 + dy * LEVEL_KICK * 3
        self.speed = max(-6.0, min(6.0, self.speed))
        self.moved = True
        if not self._timer.isActive():
            self._last = time.monotonic()
            self._timer.start()

    def _roll_on(self) -> None:
        now = time.monotonic()
        dt = min(0.05, now - self._last)
        self._last = now
        self.roll(dt)

    def roll(self, dt: float) -> None:
        self.place += self.speed * dt
        if self.place < 0:
            self.place, self.speed = 0.0, -self.speed * LEVEL_BOUNCE
        elif self.place > 1:
            self.place, self.speed = 1.0, -self.speed * LEVEL_BOUNCE
        self.speed *= math.exp(-LEVEL_FRICTION * dt)
        if abs(self.speed) < LEVEL_SETTLED:
            self.speed = 0.0
            self._timer.stop()
            if self.moved:
                self.moved = False
                value = round(self.place * 100)
                self.said.emit(t("The bubble stopped at {value}%", value=value))
                self._want(value)
        self.update()

    def stopped(self) -> None:
        self.speed = 0.0
        if self._timer.isActive():
            self.roll(0.0)

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        tube = self.TUBE
        # the wooden body
        body = tube.adjusted(-22, -26, 22, 26)
        p.setPen(QPen(QColor("#5c3b1e"), 2))
        p.setBrush(QColor("#c8913f"))
        p.drawRoundedRect(body, 14, 14)
        # the glass and the liquid
        liquid = QLinearGradient(tube.topLeft(), tube.bottomLeft())
        liquid.setColorAt(0, QColor("#e9ffd0"))
        liquid.setColorAt(1, QColor("#9fdc5a"))
        p.setBrush(QBrush(liquid))
        p.setPen(QPen(QColor("#33521a"), 2))
        p.drawRoundedRect(tube, tube.height() / 2, tube.height() / 2)
        # the marks
        p.setFont(pixel_font(self, 10, QFont.Weight.Bold))
        for mark in range(0, 101, 10):
            x = tube.left() + self.BUBBLE_W / 2 + (tube.width() - self.BUBBLE_W) * mark / 100
            p.setPen(QPen(QColor("#33521a"), 2 if mark % 50 == 0 else 1))
            p.drawLine(
                QPointF(x, tube.top() + 4), QPointF(x, tube.top() + (16 if mark % 50 == 0 else 10))
            )
            p.setPen(QColor("#3a2410"))
            p.drawText(
                QRectF(x - 14, body.bottom() - 20, 28, 16), Qt.AlignmentFlag.AlignCenter, str(mark)
            )
        # the bubble
        x = tube.left() + self.BUBBLE_W / 2 + (tube.width() - self.BUBBLE_W) * self.place
        bubble = QRectF(x - self.BUBBLE_W / 2, tube.top() + 9, self.BUBBLE_W, tube.height() - 18)
        shine = QRadialGradient(bubble.center() + QPointF(-8, -6), self.BUBBLE_W / 2)
        shine.setColorAt(0, QColor("#ffffff"))
        shine.setColorAt(1, QColor(255, 255, 255, 90))
        p.setBrush(QBrush(shine))
        p.setPen(QPen(QColor(255, 255, 255, 200), 1.5))
        p.drawEllipse(bubble)
        p.setPen(QColor(theme.TEXT))
        p.setFont(pixel_font(self, 26, QFont.Weight.Bold))
        p.drawText(
            QRectF(0, 4, GADGET_W, 34), Qt.AlignmentFlag.AlignCenter, f"{round(self.place * 100)}%"
        )
        p.setPen(QColor(theme.MUTED))
        p.setFont(pixel_font(self, 12))
        p.drawText(
            QRectF(10, body.bottom() + 8, GADGET_W - 20, 40),
            Qt.AlignmentFlag.AlignHCenter | Qt.TextFlag.TextWordWrap,
            t("Shake the window!"),
        )
        p.end()


# ----- 6. snake -----

SNAKE_COLS = 22
SNAKE_ROWS = 10
SNAKE_CELL = 17
SNAKE_MS = 150
SNAKE_PER_PIECE = 5  # each piece of the snake is 5% of volume
_DIRECTIONS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
_KEYS = {
    Qt.Key.Key_Up: "up",
    Qt.Key.Key_W: "up",
    Qt.Key.Key_Down: "down",
    Qt.Key.Key_S: "down",
    Qt.Key.Key_Left: "left",
    Qt.Key.Key_A: "left",
    Qt.Key.Key_Right: "right",
    Qt.Key.Key_D: "right",
}


class Snake(Gadget):
    NAME = "snake"

    def __init__(self, seed: int | None = None) -> None:
        super().__init__()
        self.random = random.Random(seed)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.body: deque[tuple[int, int]] = deque()
        self.heading = "right"
        self._next = "right"
        self.food = (0, 0)
        self.crashed = False
        self._timer = QTimer(self)
        self._timer.setInterval(SNAKE_MS)
        self._timer.timeout.connect(self.step)
        self._reset(2)

    def hint(self) -> str:
        return t(
            "Arrows or WASD. Each piece is 5% of volume; a wall or your own tail means silence."
        )

    @property
    def running(self) -> bool:
        return self._timer.isActive()

    def _reset(self, length: int) -> None:
        length = max(1, min(SNAKE_COLS - 2, length))
        row = SNAKE_ROWS // 2
        start = max(length - 1, SNAKE_COLS // 2 - 2)
        self.body = deque((start - index, row) for index in range(length))
        self.heading = self._next = "right"
        self._place_food()

    def _place_food(self) -> None:
        free = [
            (col, row)
            for col in range(SNAKE_COLS)
            for row in range(SNAKE_ROWS)
            if (col, row) not in self.body
        ]
        self.food = self.random.choice(free) if free else (0, 0)

    def start(self) -> None:
        if self.running:
            return
        if not self.crashed:
            # the snake starts as long as the volume is now
            self._reset(max(1, round(self.volume / SNAKE_PER_PIECE)))
        self.crashed = False
        self._timer.start()
        self.said.emit(t("Go! Length {length}", length=len(self.body)))
        self.update()

    def turn(self, heading: str) -> None:
        dx, dy = _DIRECTIONS[heading]
        hx, hy = _DIRECTIONS[self.heading]
        if (dx, dy) != (-hx, -hy):
            self._next = heading

    def step(self) -> None:
        self.heading = self._next
        dx, dy = _DIRECTIONS[self.heading]
        col, row = self.body[0]
        head = (col + dx, row + dy)
        grows = head == self.food
        body = list(self.body) if grows else list(self.body)[:-1]
        if not (0 <= head[0] < SNAKE_COLS and 0 <= head[1] < SNAKE_ROWS) or head in body:
            self._crash()
            return
        self.body.appendleft(head)
        if grows:
            self._place_food()
            value = min(100, len(self.body) * SNAKE_PER_PIECE)
            self.said.emit(
                t("Yum! Length {length}: volume {value}%", length=len(self.body), value=value)
            )
            self._want(value)
        else:
            self.body.pop()
        self.update()

    def _crash(self) -> None:
        self._timer.stop()
        self.crashed = True
        self.said.emit(t("Bang! The snake crashed: silence. An arrow starts again."))
        self._want(0)
        self._reset(1)
        self.update()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        heading = _KEYS.get(Qt.Key(event.key()))
        if heading is None:
            super().keyPressEvent(event)
            return
        if not self.running:
            self.start()
        self.turn(heading)
        event.accept()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        self.setFocus()

    def started(self) -> None:
        self.setFocus()

    def stopped(self) -> None:
        self._timer.stop()

    def _origin(self) -> QPointF:
        return QPointF((GADGET_W - SNAKE_COLS * SNAKE_CELL) / 2, 34)

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        o = self._origin()
        field = QRectF(o.x(), o.y(), SNAKE_COLS * SNAKE_CELL, SNAKE_ROWS * SNAKE_CELL)
        p.setPen(QPen(QColor(theme.RED), 3))
        p.setBrush(blend(theme.BG_CARD, "#000000", 0.3))
        p.drawRect(field)
        cell = SNAKE_CELL

        def box(col: int, row: int, inset: float) -> QRectF:
            return QRectF(
                o.x() + col * cell + inset,
                o.y() + row * cell + inset,
                cell - 2 * inset,
                cell - 2 * inset,
            )

        p.setPen(QColor(theme.AMBER))
        p.setFont(pixel_font(self, 14, QFont.Weight.Bold))
        p.drawText(box(*self.food, 0), Qt.AlignmentFlag.AlignCenter, "♪")
        p.setPen(Qt.PenStyle.NoPen)
        for index, (col, row) in enumerate(self.body):
            share = index / max(1, len(self.body) - 1)
            p.setBrush(
                blend(theme.ACCENT, theme.BG_CARD, 0.45 * share) if index else QColor(theme.GREEN)
            )
            p.drawRoundedRect(box(col, row, 1.5), 5, 5)
        value = min(100, len(self.body) * SNAKE_PER_PIECE)
        p.setPen(QColor(theme.TEXT))
        p.setFont(pixel_font(self, 14, QFont.Weight.Bold))
        p.drawText(
            QRectF(0, 6, GADGET_W, 22),
            Qt.AlignmentFlag.AlignCenter,
            t("Length {length} = {value}%", length=len(self.body), value=value),
        )
        if not self.running:
            p.setPen(QColor(theme.TEXT))
            p.setBrush(tint(theme.BG_CARD, 225))
            note = QRectF(field.center().x() - 160, field.center().y() - 22, 320, 44)
            p.drawRoundedRect(note, 10, 10)
            p.setFont(pixel_font(self, 14))
            text = (
                t("Silence. An arrow starts again")
                if self.crashed
                else t("Press an arrow to start")
            )
            p.drawText(note, Qt.AlignmentFlag.AlignCenter, text)
        p.end()
