"""Controls that are simply awkward, no game in them: plus and minus that swap corners, a
slider that swings by itself, a slider that hides under the rest of the window, a helper who
pops up at every touch and a hundred boxes to tick.
"""

from __future__ import annotations

import math
import random
import time
from collections.abc import Callable

from PySide6.QtCore import (
    QEasingCurve,
    QPoint,
    QPointF,
    QPropertyAnimation,
    QRectF,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import QColor, QFont, QMouseEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QLabel, QPushButton, QWidget

from ...core.i18n import t
from .. import theme
from .gadget import FRAME_MS, GADGET_H, GADGET_W, Gadget, pixel_font, tint

# ----- plus and minus -----

PLUS_STEP = 5  # % a press


class PlusMinus(Gadget):
    """A + and a − in opposite corners; after each press they swap places."""

    NAME = "plusminus"
    BUTTON = 54

    def __init__(self) -> None:
        super().__init__()
        self.target = self.volume
        self.swapped = False  # False: + top left, − bottom right
        self.plus = QPushButton("+", self)
        self.minus = QPushButton("−", self)
        for button in (self.plus, self.minus):
            button.setObjectName("labAction")
            button.setFixedSize(self.BUTTON, self.BUTTON)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setStyleSheet("font-size: 26px; padding: 0px;")
        self.plus.clicked.connect(lambda: self.press(PLUS_STEP))
        self.minus.clicked.connect(lambda: self.press(-PLUS_STEP))
        self._place()

    def hint(self) -> str:
        return t(
            "Plus and minus, {step}% a press. They swap corners after every press.", step=PLUS_STEP
        )

    def started(self) -> None:
        self.target = self.volume
        self.update()

    def corners(self) -> tuple[QPoint, QPoint]:
        """Where the top left and the bottom right buttons stand."""
        return QPoint(6, 6), QPoint(GADGET_W - self.BUTTON - 6, GADGET_H - self.BUTTON - 6)

    def _place(self) -> None:
        first, second = self.corners()
        self.plus.move(second if self.swapped else first)
        self.minus.move(first if self.swapped else second)

    def press(self, step: int) -> None:
        self.target = max(0, min(100, self.target + step))
        self._want(self.target)
        self.swapped = not self.swapped
        self._place()
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setPen(QColor(theme.TEXT))
        p.setFont(pixel_font(self, 44, QFont.Weight.Black))
        p.drawText(
            QRectF(0, 0, GADGET_W, GADGET_H), Qt.AlignmentFlag.AlignCenter, f"{self.target}%"
        )
        p.end()


# ----- the pendulum -----

PENDULUM_PERIOD = 2.4  # seconds for there and back


def pendulum_value(seconds: float) -> int:
    """Where the swinging knob is after `seconds`: slow at the ends, fast in the middle."""
    return round(50 - 50 * math.cos(2 * math.pi * seconds / PENDULUM_PERIOD))


class Pendulum(Gadget):
    """The slider swings by itself; Stop takes the level it is at."""

    NAME = "pendulum"
    TRACK = QRectF(30, 96, GADGET_W - 60, 10)

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        super().__init__()
        self.clock = clock
        self.since = clock()
        self.stopped_at: int | None = None
        self._timer = QTimer(self)
        self._timer.setInterval(FRAME_MS)
        self._timer.timeout.connect(self.update)
        self.button = QPushButton(t("Stop"), self)
        self.button.setObjectName("labAction")
        self.button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.button.setFixedSize(160, 44)
        self.button.move((GADGET_W - 160) // 2, 160)
        self.button.clicked.connect(self.toggle)

    def hint(self) -> str:
        return t("The slider swings by itself. Press Stop at the right moment.")

    def value(self) -> int:
        if self.stopped_at is not None:
            return self.stopped_at
        return pendulum_value(self.clock() - self.since)

    def started(self) -> None:
        self._timer.start()

    def stopped(self) -> None:
        self._timer.stop()

    def toggle(self) -> None:
        if self.stopped_at is None:
            self.stopped_at = self.value()
            self.button.setText(t("Swing again"))
            self.said.emit(t("Stopped at {value}%", value=self.stopped_at))
            self._want(self.stopped_at)
        else:
            # it starts again from where it stopped
            share = self.stopped_at / 100
            phase = math.acos(max(-1.0, min(1.0, 1 - 2 * share))) / (2 * math.pi) * PENDULUM_PERIOD
            self.since = self.clock() - phase
            self.stopped_at = None
            self.button.setText(t("Stop"))
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        track = self.TRACK
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(theme.BORDER))
        p.drawRoundedRect(track, 5, 5)
        value = self.value()
        x = track.left() + track.width() * value / 100
        p.setBrush(QColor(theme.ACCENT))
        p.drawRoundedRect(QRectF(track.left(), track.top(), x - track.left(), track.height()), 5, 5)
        p.setPen(QColor(theme.MUTED))
        p.setFont(pixel_font(self, 12))
        for mark in (0, 50, 100):
            mx = track.left() + track.width() * mark / 100
            p.drawText(
                QRectF(mx - 20, track.bottom() + 8, 40, 16), Qt.AlignmentFlag.AlignCenter, str(mark)
            )
        # the rope from the top, as on a real pendulum
        p.setPen(QPen(tint(theme.MUTED, 140), 1.5))
        p.drawLine(QPointF(GADGET_W / 2, 6), QPointF(x, track.center().y() - 14))
        p.setBrush(QColor(theme.TEXT))
        p.setPen(QPen(QColor(theme.ACCENT), 3))
        p.drawEllipse(QPointF(x, track.center().y()), 14, 14)
        if self.stopped_at is not None:
            p.setPen(QColor(theme.TEXT))
            p.setFont(pixel_font(self, 22, QFont.Weight.Black))
            p.drawText(QRectF(0, 40, GADGET_W, 30), Qt.AlignmentFlag.AlignCenter, f"{value}%")
        p.end()


# ----- hide and seek -----

HIDE_MOVE_MS = 2600  # how often the slider moves to a new place
HIDE_SLIDER_W = 190
HIDE_SLIDER_H = 30


class SneakySlider(QWidget):
    """A plain slider: a press or a drag anywhere on it picks the level under the mouse."""

    picked = Signal(int)

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setFixedSize(HIDE_SLIDER_W, HIDE_SLIDER_H)
        self.value = 50
        self.dragging = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def knob_x(self) -> float:
        return 12 + (self.width() - 24) * self.value / 100

    def _value_at(self, x: float) -> int:
        return max(0, min(100, round((x - 12) / (self.width() - 24) * 100)))

    def mousePressEvent(self, event: QMouseEvent) -> None:
        self.dragging = True
        self.value = self._value_at(event.position().x())
        self.update()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self.dragging:
            self.value = self._value_at(event.position().x())
            self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self.dragging:
            self.dragging = False
            self.picked.emit(self.value)

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        middle = self.height() / 2
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(theme.BORDER))
        p.drawRoundedRect(QRectF(12, middle - 4, self.width() - 24, 8), 4, 4)
        p.setBrush(QColor(theme.ACCENT))
        p.drawRoundedRect(QRectF(12, middle - 4, self.knob_x() - 12, 8), 4, 4)
        p.setBrush(QColor(theme.TEXT))
        p.drawEllipse(QPointF(self.knob_x(), middle), 10, 10)
        p.end()


class HideAndSeek(Gadget):
    """The slider wanders under the rest of the window, and a "drag here" hint sits on it."""

    NAME = "hide"

    def __init__(self, seed: int | None = None) -> None:
        super().__init__()
        self.random = random.Random(seed)
        self.slider = SneakySlider(self)
        self.slider.picked.connect(self._picked)
        # the rest of the window it hides under
        self.covers: list[QLabel] = []
        for text, rect in (
            (t("📢 Advertisement"), (0, 0, 170, 120)),
            (t("⚙ Settings you will never need"), (250, 110, 210, 120)),
            (t("📋 Terms of use"), (150, 70, 120, 70)),
        ):
            cover = QLabel(text, self)
            cover.setWordWrap(True)
            cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cover.setGeometry(*rect)
            cover.setStyleSheet(
                f"background: {theme.BG_CARD}; color: {theme.MUTED};"
                f" border: 1px solid {theme.BORDER}; border-radius: 10px;"
                " font-size: 13px; padding: 6px;"
            )
            self.covers.append(cover)
        self.tip = QLabel("👇 " + t("Drag here"), self)
        self.tip.setObjectName("labTip")
        self.tip.setStyleSheet(
            f"background: {theme.ACCENT}; color: #ffffff; border-radius: 9px; font-size: 13px;"
            " font-weight: 700; padding: 4px 10px;"
        )
        self.tip.adjustSize()
        self._move = QPropertyAnimation(self.slider, b"pos", self)
        self._move.setDuration(900)
        self._move.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self._move.valueChanged.connect(self._follow)
        self._timer = QTimer(self)
        self._timer.setInterval(HIDE_MOVE_MS)
        self._timer.timeout.connect(self.wander)
        self._follow_timer = QTimer(self)
        self._follow_timer.setInterval(FRAME_MS)
        self._follow_timer.timeout.connect(self._follow)
        self.slider.move(140, 100)
        for cover in self.covers:
            cover.raise_()
        self.tip.raise_()
        self._follow()

    def hint(self) -> str:
        return t("The volume slider is here somewhere. The hint shows where to drag it.")

    def started(self) -> None:
        self.slider.value = self.volume
        self._timer.start()
        self._follow_timer.start()
        self._follow()

    def stopped(self) -> None:
        self._timer.stop()
        self._follow_timer.stop()
        self._move.stop()

    def wander(self) -> None:
        """Glide to another place, mostly under something."""
        if self.slider.dragging:
            return
        x = self.random.randint(0, GADGET_W - HIDE_SLIDER_W)
        y = self.random.randint(0, GADGET_H - HIDE_SLIDER_H)
        self._move.stop()
        self._move.setStartValue(self.slider.pos())
        self._move.setEndValue(QPoint(x, y))
        self._move.start()

    def tip_rect(self) -> QRectF:
        return QRectF(self.tip.geometry())

    def knob_rect(self) -> QRectF:
        """The slider's knob, in this widget's coordinates."""
        center = QPointF(self.slider.pos()) + QPointF(self.slider.knob_x(), HIDE_SLIDER_H / 2)
        return QRectF(center.x() - 10, center.y() - 10, 20, 20)

    def _follow(self, *_args: object) -> None:
        """The hint sits right on the knob, so the knob itself can't be seen or caught."""
        knob = self.knob_rect().center()
        size = self.tip.size()
        self.tip.move(round(knob.x() - size.width() / 2), round(knob.y() - size.height() / 2))
        self.slider.update()

    def _picked(self, value: int) -> None:
        self.said.emit(t("Found it: {value}%", value=value))
        self._want(value)


# ----- the helper -----


class Helper(Gadget):
    """A slider, and a helper who pops up over it at every touch to offer help."""

    NAME = "helper"
    ADVICE = 50  # what the helper sets when you accept the help

    def __init__(self) -> None:
        super().__init__()
        self.slider = SneakySlider(self)
        self.slider.setFixedSize(GADGET_W - 80, HIDE_SLIDER_H)
        self.slider.move(40, 60)
        self.slider.picked.connect(self._picked)
        self.promised = False  # "don't show again" was pressed (it shows anyway)
        self.popup = QWidget(self)
        self.popup.setObjectName("labHelper")
        self.popup.setGeometry(40, 20, GADGET_W - 80, 190)
        self.popup.setStyleSheet(
            f"QWidget#labHelper {{ background: {theme.BG_CARD}; border: 2px solid {theme.ACCENT};"
            " border-radius: 14px; }"
        )
        self.face = _HelperFace(self.popup)
        self.face.setGeometry(10, 12, 70, 90)
        self.words = QLabel(self.popup)
        self.words.setWordWrap(True)
        self.words.setGeometry(90, 12, GADGET_W - 80 - 100, 90)
        self.words.setStyleSheet(f"color: {theme.TEXT}; font-size: 14px; background: transparent;")
        self.yes = QPushButton(t("Yes, help me"), self.popup)
        self.no = QPushButton(t("No"), self.popup)
        self.never = QPushButton(t("Don't show again"), self.popup)
        for index, button in enumerate((self.yes, self.no)):
            button.setObjectName("labAction" if index == 0 else "labPlain")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setGeometry(90 + index * 140, 108, 130, 38)
        self.never.setObjectName("labLink")
        self.never.setCursor(Qt.CursorShape.PointingHandCursor)
        self.never.setStyleSheet(
            f"background: transparent; border: none; color: {theme.MUTED}; font-size: 12px;"
            " text-decoration: underline;"
        )
        self.never.setGeometry(90, 152, 270, 26)
        self.yes.clicked.connect(self.accept)
        self.no.clicked.connect(self.dismiss)
        self.never.clicked.connect(self.promise)
        self.popup.hide()

    def hint(self) -> str:
        return t("An ordinary slider. Almost.")

    def started(self) -> None:
        self.slider.value = self.volume
        self.slider.update()

    def stopped(self) -> None:
        self.popup.hide()

    def _picked(self, value: int) -> None:
        self._want(value)
        self.pop_up()

    def pop_up(self) -> None:
        """At every touch of the volume."""
        if self.promised:
            text = t("I promised not to show up, but you clearly need help with the volume.")
        else:
            text = t("It looks like you're trying to change the volume. Would you like help?")
        self.words.setText(text)
        self.popup.show()
        self.popup.raise_()

    def accept(self) -> None:
        self.popup.hide()
        self.slider.value = self.ADVICE
        self.slider.update()
        self.said.emit(t("The helper set {value}%: most people like it", value=self.ADVICE))
        self._want(self.ADVICE)

    def dismiss(self) -> None:
        self.popup.hide()

    def promise(self) -> None:
        self.promised = True
        self.popup.hide()
        self.said.emit(t("The helper promised not to show up again"))


class _HelperFace(QWidget):
    """The helper: a small speaker with eyes (it is very eager)."""

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        p.setBrush(QColor(theme.ACCENT))
        p.setPen(QPen(QColor(theme.TEXT), 2))
        p.drawRoundedRect(QRectF(8, 10, w - 16, h - 20), 12, 12)
        p.setBrush(QColor(theme.BG_CARD))
        p.drawEllipse(QPointF(w / 2, h * 0.62), w * 0.22, w * 0.22)
        p.setBrush(QColor("#ffffff"))
        p.setPen(QPen(QColor("#1b1b1f"), 1.5))
        for dx in (-0.16, 0.16):
            p.drawEllipse(QPointF(w / 2 + w * dx, h * 0.3), 7, 9)
        p.setBrush(QColor("#1b1b1f"))
        for dx in (-0.16, 0.16):
            p.drawEllipse(QPointF(w / 2 + w * dx + 2, h * 0.3 + 2), 3, 4)
        p.end()


# ----- a hundred boxes -----

BOXES = 100
BOXES_APPLY_MS = 700  # the volume follows the boxes once they stop changing


class Checkboxes(Gadget):
    """A hundred boxes to tick: the volume is how many are ticked. There is no "tick all"."""

    NAME = "boxes"
    CELL = 17.0
    LEFT = 20.0
    TOP = 62.0

    def __init__(self) -> None:
        super().__init__()
        self.ticked = [False] * BOXES
        self._drag: bool | None = None  # what a drag sets the boxes to
        self._apply = QTimer(self)
        self._apply.setSingleShot(True)
        self._apply.setInterval(BOXES_APPLY_MS)
        self._apply.timeout.connect(self.apply)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def hint(self) -> str:
        return t("The volume is how many boxes are ticked. There is no Select all button.")

    @property
    def count(self) -> int:
        return sum(self.ticked)

    def started(self) -> None:
        if self.count != self.volume:
            self.ticked = [index < self.volume for index in range(BOXES)]
            self.update()

    def stopped(self) -> None:
        if self._apply.isActive():
            self._apply.stop()
            self.apply()

    def box_rect(self, index: int) -> QRectF:
        row, column = divmod(index, 20)
        return QRectF(
            self.LEFT + column * (self.CELL + 4),
            self.TOP + row * (self.CELL + 4) * 1.0,
            self.CELL,
            self.CELL,
        )

    def box_at(self, point: QPointF) -> int | None:
        for index in range(BOXES):
            if self.box_rect(index).adjusted(-2, -2, 2, 2).contains(point):
                return index
        return None

    def toggle(self, index: int, value: bool | None = None) -> None:
        self.ticked[index] = not self.ticked[index] if value is None else value
        self._apply.start()
        self.update()

    def apply(self) -> None:
        self._apply.stop()
        self.said.emit(t("{count} boxes ticked", count=self.count))
        self._want(self.count)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        index = self.box_at(event.position())
        if index is not None:
            self._drag = not self.ticked[index]
            self.toggle(index, self._drag)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        index = self.box_at(event.position())
        if index is not None and self._drag is not None and self.ticked[index] != self._drag:
            self.toggle(index, self._drag)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag = None

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        for index, ticked in enumerate(self.ticked):
            box = self.box_rect(index)
            p.setPen(QPen(QColor(theme.ACCENT if ticked else theme.BORDER), 1.5))
            p.setBrush(QColor(theme.ACCENT) if ticked else tint(theme.BG_INPUT, 200))
            p.drawRoundedRect(box, 4, 4)
            if ticked:
                p.setPen(QPen(QColor("#ffffff"), 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawLine(
                    QPointF(box.left() + 4, box.center().y()),
                    QPointF(box.left() + 7.5, box.bottom() - 4),
                )
                p.drawLine(
                    QPointF(box.left() + 7.5, box.bottom() - 4),
                    QPointF(box.right() - 3.5, box.top() + 4),
                )
        p.setPen(QColor(theme.MUTED))
        p.setFont(pixel_font(self, 13))
        p.drawText(
            QRectF(0, 26, GADGET_W, 18),
            Qt.AlignmentFlag.AlignCenter,
            t("Ticked: {count}", count=self.count),
        )
        p.end()
