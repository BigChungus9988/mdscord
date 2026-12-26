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
    QPoint,
    QPointF,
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

    def follow(self, value: int) -> None:
        if value != self.target:
            self.target = value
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

HIDE_SLIDER_H = 30
HIDE_ROWS = 3
HIDE_ROW_H = 58
HIDE_TAB_W = 64  # what stays of a card once it is slid aside
HIDE_OPEN_SECONDS = 4.0  # an open card slides back after this long untouched
HIDE_BACK_SECONDS = 1.2  # and this long after a level was picked
HIDE_MOVE_SECONDS = 7.0  # with every card shut, the slider moves to another one this often
HIDE_GIGGLE_EVERY = 2.5  # the card it hides behind shakes now and then
HIDE_GIGGLE_SECONDS = 0.45
HIDE_SLIDE_STEP = 0.18  # a card's slide per frame (of the whole way)


class SneakySlider(QWidget):
    """A plain slider: a press or a drag anywhere on it picks the level under the mouse."""

    picked = Signal(int)

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setFixedSize(190, HIDE_SLIDER_H)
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
        _draw_slider(p, QRectF(self.rect()), self.value)
        p.end()


def _draw_slider(p: QPainter, rect: QRectF, value: int) -> None:
    """A slider's track, its filled part and the knob, across `rect`."""
    middle = rect.center().y()
    left, width = rect.left() + 12, rect.width() - 24
    knob = left + width * value / 100
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(theme.BORDER))
    p.drawRoundedRect(QRectF(left, middle - 4, width, 8), 4, 4)
    p.setBrush(QColor(theme.ACCENT))
    p.drawRoundedRect(QRectF(left, middle - 4, knob - left, 8), 4, 4)
    p.setBrush(QColor(theme.TEXT))
    p.drawEllipse(QPointF(knob, middle), 10, 10)


class HideAndSeek(Gadget):
    """The slider hides behind one of three cards; a click slides a card aside to look.

    The card it hides behind giggles (shakes a little) now and then. While a card is open the
    slider stays put and works as usual; once it is shut again the slider may move on.
    """

    NAME = "hide"

    def __init__(
        self, seed: int | None = None, clock: Callable[[], float] = time.monotonic
    ) -> None:
        super().__init__()
        self.random = random.Random(seed)
        self.clock = clock
        self.covers = [
            t("📢 Advertisement"),
            t("⚙ Settings you will never need"),
            t("📋 Terms of use"),
        ]
        self.hidden_in = self.random.randrange(HIDE_ROWS)
        self.slid = [0.0] * HIDE_ROWS  # how far each card is slid aside, 0 (shut) to 1
        self.open_row: int | None = None
        self.close_at = 0.0
        self.moved_at = self.clock()
        self.dragging = False
        self.value = 50
        self.setMouseTracking(True)
        self._frame = QTimer(self)
        self._frame.setInterval(FRAME_MS)
        self._frame.timeout.connect(self.tick)

    def hint(self) -> str:
        return t(
            "The slider hides behind one of the cards. Click a card to look behind it: the one "
            "that giggles is a good guess."
        )

    def started(self) -> None:
        self.value = self.volume
        self.moved_at = self.clock()
        self._frame.start()

    def stopped(self) -> None:
        self._frame.stop()
        self.dragging = False

    # where things are

    def row_rect(self, row: int) -> QRectF:
        top = (GADGET_H - HIDE_ROWS * HIDE_ROW_H - (HIDE_ROWS - 1) * 12) / 2
        return QRectF(20, top + row * (HIDE_ROW_H + 12), GADGET_W - 40, HIDE_ROW_H)

    def track_rect(self, row: int) -> QRectF:
        """The slider's place in a row: clear of the tab left by the slid card."""
        rect = self.row_rect(row)
        return QRectF(
            rect.left() + 8,
            rect.center().y() - HIDE_SLIDER_H / 2,
            rect.width() - HIDE_TAB_W - 20,
            HIDE_SLIDER_H,
        )

    def cover_rect(self, row: int) -> QRectF:
        """The card: slid aside it shrinks to a tab at the row's right end."""
        rect = self.row_rect(row)
        shift = self.slid[row] * (rect.width() - HIDE_TAB_W)
        return rect.adjusted(shift, 0, 0, 0).translated(self._giggle(row), 0)

    def knob_center(self) -> QPointF:
        track = self.track_rect(self.hidden_in)
        return QPointF(
            track.left() + 12 + (track.width() - 24) * self.value / 100, track.center().y()
        )

    def found(self) -> bool:
        """Whether the slider can be reached: its card is slid all the way aside."""
        return self.open_row == self.hidden_in and self.slid[self.hidden_in] >= 0.99

    def row_at(self, point: QPointF) -> int | None:
        for row in range(HIDE_ROWS):
            if self.row_rect(row).adjusted(0, -6, 0, 6).contains(point):
                return row
        return None

    def _giggle(self, row: int) -> float:
        if row != self.hidden_in or self.open_row is not None:
            return 0.0
        phase = (self.clock() - self.moved_at) % HIDE_GIGGLE_EVERY
        if phase > HIDE_GIGGLE_SECONDS:
            return 0.0
        return 4.0 * math.sin(phase / HIDE_GIGGLE_SECONDS * math.pi * 6)

    # what happens

    def look(self, row: int) -> None:
        """Slide card `row` aside (the open one, if another, slides back)."""
        if self.open_row == row:
            self.shut()
            return
        self.open_row = row
        self.close_at = self.clock() + HIDE_OPEN_SECONDS
        if row != self.hidden_in:
            self.said.emit(t("Nobody here 🙈"))

    def shut(self) -> None:
        self.open_row = None
        self.dragging = False

    def wander(self) -> None:
        """Move behind another card (only while every card is shut)."""
        if self.open_row is not None or any(self.slid):
            return
        self.hidden_in = self.random.choice([r for r in range(HIDE_ROWS) if r != self.hidden_in])
        self.moved_at = self.clock()

    def tick(self) -> None:
        now = self.clock()
        if self.open_row is not None and not self.dragging and now >= self.close_at:
            self.shut()
        for row in range(HIDE_ROWS):
            goal = 1.0 if row == self.open_row else 0.0
            step = HIDE_SLIDE_STEP if goal > self.slid[row] else -HIDE_SLIDE_STEP
            if self.slid[row] != goal:
                self.slid[row] = max(0.0, min(1.0, self.slid[row] + step))
                if abs(self.slid[row] - goal) < HIDE_SLIDE_STEP / 2:
                    self.slid[row] = goal
        if now - self.moved_at >= HIDE_MOVE_SECONDS:
            if self.open_row is None and not any(self.slid):
                self.wander()
            else:
                self.moved_at = now - HIDE_MOVE_SECONDS / 2  # try again a bit later
        self.update()

    def _value_at(self, x: float) -> int:
        track = self.track_rect(self.hidden_in)
        return max(0, min(100, round((x - track.left() - 12) / (track.width() - 24) * 100)))

    # the mouse

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return
        point = event.position()
        if self.found() and self.track_rect(self.hidden_in).adjusted(0, -8, 0, 8).contains(point):
            self.dragging = True
            self.value = self._value_at(point.x())
            self.update()
            return
        row = self.row_at(point)
        if row is not None:
            self.look(row)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self.dragging:
            self.value = self._value_at(event.position().x())
            self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if not self.dragging:
            return
        self.dragging = False
        self.close_at = self.clock() + HIDE_BACK_SECONDS
        self.said.emit(t("Found it: {value}%", value=self.value))
        self._want(self.value)

    # drawing

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setClipRect(QRectF(self.rect()))
        font = QFont(self.font())
        font.setPixelSize(13)
        for row in range(HIDE_ROWS):
            rect = self.row_rect(row)
            # behind the card: the slider, or nothing much
            p.setPen(QPen(QColor(theme.BORDER), 1, Qt.PenStyle.DashLine))
            p.setBrush(QColor(theme.BG_INPUT))
            p.drawRoundedRect(rect, 10, 10)
            if row == self.hidden_in:
                _draw_slider(p, self.track_rect(row), self.value)
            elif self.slid[row] > 0:
                p.setFont(font)
                p.setPen(QColor(theme.MUTED))
                p.drawText(self.track_rect(row), Qt.AlignmentFlag.AlignCenter, "🕸")
            # the card
            cover = self.cover_rect(row)
            p.setPen(QPen(QColor(theme.ACCENT if self.open_row == row else theme.BORDER), 1.5))
            p.setBrush(QColor(theme.BG_CARD))
            p.drawRoundedRect(cover, 10, 10)
            p.setFont(font)
            p.setPen(QColor(theme.MUTED))
            if self.slid[row] > 0.5:
                p.drawText(
                    QRectF(cover.left(), cover.top(), HIDE_TAB_W, cover.height()),
                    Qt.AlignmentFlag.AlignCenter,
                    "◀",
                )
            else:
                p.drawText(
                    cover.adjusted(12, 0, -12, 0), Qt.AlignmentFlag.AlignCenter, self.covers[row]
                )
        p.end()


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

    def follow(self, value: int) -> None:
        # not while boxes are being ticked (their count is sent a moment later)
        if self._apply.isActive() or self._drag is not None or self.count == value:
            return
        self.ticked = [index < value for index in range(BOXES)]
        self.update()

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
