"""The experimental version: a box at the bottom of the window turns on absurd controls.

Off (the default), everything works as usual. On:
- the volume level (the "100%" beside the volume) opens a window (see lab.py) with twenty-one
  silly ways to set the volume;
- the Next button runs away from the mouse, and gets tired after a few escapes; once caught it
  asks six questions about the song before it skips it (see survey.py);
- the track's bar is chewing gum: it stretches behind the mouse and gives back part of the
  pull when let go, so a seek lands short of where it was let go.

Whatever the lab picks reaches the bot slowly when it is louder (RAMP_STEP every RAMP_MS), so
that a lucky spin of the roulette never blasts anyone's ears. The way marked with a star is
drawn in the main window in place of the volume slider and works right there; with no star the
normal slider, the media keys and the tray menu keep working as usual.
"""

from __future__ import annotations

import math
import random
import time
from collections.abc import Callable
from typing import TYPE_CHECKING

import shiboken6
from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QObject,
    QPoint,
    QPointF,
    QPropertyAnimation,
    QRect,
    QRectF,
    QSize,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QCursor,
    QFont,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QPixmap,
    QRegion,
)
from PySide6.QtWidgets import (
    QAbstractButton,
    QBoxLayout,
    QCheckBox,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QVBoxLayout,
    QWidget,
)

from ...core.i18n import t
from .. import theme
from ..widgets import WindowFit, button

if TYPE_CHECKING:
    from ..playback import PickSlider, PlaybackPanel

# A louder level is reached step by step: at most RAMP_STEP points every RAMP_MS (30 a second).
# A quieter one is taken at once.
RAMP_STEP = 3
RAMP_MS = 100

# The runaway Next button: how close the mouse may come (pixels from its edge), how far it
# jumps at least, how many escapes before it gets tired and for how long it then stays put.
RUN_NEAR = 40
RUN_LEAST_JUMP = 150
RUN_ESCAPES = 6
RUN_TIRED_SECONDS = 4.0
# With the mouse away this long, it walks back to its place.
RUN_HOME_SECONDS = 3.0
RUN_WATCH_MS = 30
# Room above the button for its speech bubble.
RUN_BUBBLE_H = 26
RUN_BUBBLE_W = 150

# The chewing gum's colors.
GUM = "#ff6fae"
GUM_DARK = "#d9478a"
# How long the gum takes to spring back after it is let go.
GUM_SPRING_MS = 520


def odd_ways() -> str:
    """What the flask opens (it has no name of its own)."""
    return t("Odd ways to set the volume. A click on the volume level opens them too.")


def ramp_step(current: int, target: int) -> int:
    """The next level on the way from `current` to `target`: down at once, up slowly."""
    if target <= current:
        return target
    return min(target, current + RAMP_STEP)


class _State(QObject):
    """Whether the experimental version is on, and the odd way marked with a star.

    `changed` and `favorite_changed` tell the windows.
    """

    changed = Signal(bool)
    favorite_changed = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self.on = False
        self.favorite = ""  # a gadget's name in the lab, or "" (none)

    def set_favorite(self, name: str) -> None:
        name = (name or "").strip().lower()
        if name != self.favorite:
            self.favorite = name
            self.favorite_changed.emit(name)

    def set(self, on: bool) -> None:
        on = bool(on)
        if on != self.on:
            self.on = on
            self.changed.emit(on)


state = _State()


def enabled() -> bool:
    return state.on


def set_enabled(on: bool) -> None:
    state.set(on)


def favorite() -> str:
    """The odd volume way marked with a star ("" if none): the main one."""
    return state.favorite


def set_favorite(name: str) -> None:
    state.set_favorite(name)


class ExperimentBox(QWidget):
    """The box at the bottom of the window, and a link to the volume lab while it is ticked."""

    toggled = Signal(bool)
    lab_requested = Signal()

    def __init__(self, *, stacked: bool = False) -> None:
        super().__init__()
        self.setObjectName("experimentBox")
        self.check = QCheckBox(t("Experimental version"))
        self.check.setChecked(enabled())
        self.check.setToolTip(
            t(
                "Absurd but fun controls: odd ways to set the volume (click the volume "
                "level), a runaway Next button and a chewing-gum track bar. Untick it to "
                "get the usual ones back."
            )
        )
        self.check.toggled.connect(self.toggled.emit)
        if stacked:
            # the sidebar is narrow: a bit smaller, like the other small links there
            self.check.setStyleSheet("QCheckBox { font-size: 12px; }")
        self.lab_link = button("🧪", kind="link")
        self.lab_link.setToolTip(odd_ways())
        self.lab_link.clicked.connect(self.lab_requested.emit)
        layout = QVBoxLayout(self) if stacked else QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2 if stacked else 14)
        layout.addWidget(self.check)
        layout.addWidget(self.lab_link, alignment=Qt.AlignmentFlag.AlignLeft)
        if not stacked:
            layout.addStretch(1)
        self.lab_link.setVisible(enabled())
        state.changed.connect(self._follow)

    def _follow(self, on: bool) -> None:
        if not shiboken6.isValid(self):
            return
        self.check.blockSignals(True)
        self.check.setChecked(on)
        self.check.blockSignals(False)
        self.lab_link.setVisible(on)


# ----- the runaway Next button -----


class _Runner(QWidget):
    """What the mouse sees of the Next button while it runs: a picture of it (and a bubble)."""

    pressed = Signal()

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.picture = QPixmap()
        self.button_size = QSize(48, 48)
        self.bubble = ""
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

    def set_picture(self, picture: QPixmap, size: QSize) -> None:
        self.picture = picture
        self.button_size = size
        self.setFixedSize(max(size.width(), RUN_BUBBLE_W), size.height() + RUN_BUBBLE_H)
        self._mask()
        self.update()

    def set_bubble(self, text: str) -> None:
        if text != self.bubble:
            self.bubble = text
            self._mask()
            self.update()

    def button_rect(self) -> QRect:
        x = (self.width() - self.button_size.width()) // 2
        return QRect(QPoint(x, RUN_BUBBLE_H), self.button_size)

    def offset(self) -> QPoint:
        """Where the button sits inside this widget."""
        return self.button_rect().topLeft()

    def _mask(self) -> None:
        # Only the button (and the bubble) catch the mouse: the rest lets clicks through.
        region = QRegion(self.button_rect())
        if self.bubble:
            region = region.united(QRegion(QRect(0, 0, self.width(), RUN_BUBBLE_H)))
        self.setMask(region)

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        target = self.button_rect()
        if not self.picture.isNull():
            painter.drawPixmap(target, self.picture)
        if self.bubble:
            font = QFont(self.font())
            font.setPointSizeF(max(7.0, font.pointSizeF() * 0.85))
            painter.setFont(font)
            width = min(self.width() - 2, painter.fontMetrics().horizontalAdvance(self.bubble) + 16)
            box = QRectF((self.width() - width) / 2, 1, width, RUN_BUBBLE_H - 7)
            path = QPainterPath()
            path.addRoundedRect(box, 9, 9)
            tip = QPointF(self.width() / 2, RUN_BUBBLE_H - 1)
            path.moveTo(tip.x() - 5, box.bottom() - 1)
            path.lineTo(tip)
            path.lineTo(tip.x() + 5, box.bottom() - 1)
            painter.setPen(QPen(QColor(theme.ACCENT), 1.2))
            painter.setBrush(QColor(theme.BG_CARD))
            painter.drawPath(path.simplified())
            painter.setPen(QColor(theme.TEXT))
            painter.drawText(box, Qt.AlignmentFlag.AlignCenter, self.bubble)
        painter.end()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.button_rect().contains(
            event.position().toPoint()
        ):
            self.pressed.emit()
        event.accept()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        event.accept()


class Runaway(QObject):
    """Lets the Next button run from the mouse inside `area` (the playback card).

    The real button stays in its place, unseen and deaf to the mouse; a picture of it (the
    runner) is what the mouse chases. A click on the runner presses the real button. After
    RUN_ESCAPES escapes in a row it gets tired and lets itself be pressed for a while.
    """

    def __init__(self, target: QAbstractButton, area: QWidget, *, seed: int | None = None) -> None:
        super().__init__(area)
        self.target = target
        self.area = area
        self.random = random.Random(seed)
        self.escapes = 0
        self.tired_until = 0.0
        self.last_escape = 0.0
        self.away = False  # not in its place
        self.stopped = False
        # what a press does instead of pressing the real button (None: press it)
        self.on_press: Callable[[], object] | None = None
        self.runner = _Runner(area)
        self.runner.pressed.connect(self._press)
        self.runner.hide()
        self._effect = QGraphicsOpacityEffect(target)
        self._effect.setOpacity(0.0)
        target.setGraphicsEffect(self._effect)
        self._grab()
        target.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._animation = QPropertyAnimation(self.runner, b"pos", self)
        self._animation.finished.connect(self._landed)
        target.installEventFilter(self)
        area.installEventFilter(self)
        self._watch = QTimer(self)
        self._watch.setInterval(RUN_WATCH_MS)
        self._watch.timeout.connect(self._look)
        self._watch.start()
        self._go_home(animate=False)

    # where things are

    def home(self) -> QPoint:
        """Where the runner stands when the button is in its place."""
        return self.target.mapTo(self.area, QPoint(0, 0)) - self.runner.offset()

    def button_rect(self) -> QRect:
        """The runner's button, in the area's coordinates."""
        return self.runner.button_rect().translated(self.runner.pos())

    def _room(self) -> QRect:
        """The part of the area that is on screen (the card may be scrolled in a page)."""
        seen = self.area.visibleRegion().boundingRect().intersected(self.area.rect())
        return seen if not seen.isEmpty() else self.area.rect()

    # the mouse

    def _look(self) -> None:
        if not shiboken6.isValid(self.area) or not self.area.isVisible():
            return
        window = self.area.window()
        if not window.isActiveWindow():
            return
        self.check(self.area.mapFromGlobal(QCursor.pos()))

    def check(self, point: QPoint) -> None:
        """React to the mouse at `point` (in the area's coordinates)."""
        if not self.runner.isVisible():
            return
        now = time.monotonic()
        tired = now < self.tired_until
        if self.tired_until and not tired:
            self.tired_until = 0.0
            self.escapes = 0
            self.runner.set_bubble("")
        near = self.button_rect().adjusted(-RUN_NEAR, -RUN_NEAR, RUN_NEAR, RUN_NEAR)
        if near.contains(point):
            if tired:
                return
            self.escape(point)  # also with nothing playing: then a press does nothing
        elif self.away and now - self.last_escape > RUN_HOME_SECONDS and not tired:
            self.escapes = 0
            self.runner.set_bubble("")
            self._go_home(animate=True)

    def escape(self, point: QPoint) -> None:
        """Jump somewhere far from `point`."""
        room = self._room()
        size = self.runner.size()
        best: QPoint | None = None
        best_distance = -1.0
        for _ in range(16):
            x = self.random.randint(room.left(), max(room.left(), room.right() - size.width()))
            y = self.random.randint(room.top(), max(room.top(), room.bottom() - size.height()))
            where = QPoint(x, y)
            center = QRectF(self.runner.button_rect().translated(where)).center()
            distance = math.hypot(center.x() - point.x(), center.y() - point.y())
            if distance > best_distance:
                best, best_distance = where, distance
            if distance >= RUN_LEAST_JUMP * 1.6:
                break
        if best is None:
            return
        self.escapes += 1
        self.last_escape = time.monotonic()
        self.away = True
        self._ghost(True)
        if self.escapes >= RUN_ESCAPES:
            self.tired_until = time.monotonic() + RUN_TIRED_SECONDS
            self.runner.set_bubble(t("Fine, press me"))
        else:
            self.runner.set_bubble(
                self.random.choice([t("Nope!"), t("Missed!"), t("Catch me!"), t("Not today"), "🏃"])
            )
        self._move(best, animate=True)

    def _go_home(self, *, animate: bool) -> None:
        self.away = False
        self._move(self.home(), animate=animate, back=True)

    def _move(self, where: QPoint, *, animate: bool, back: bool = False) -> None:
        self._animation.stop()
        self.runner.raise_()
        if not animate:
            self.runner.move(where)
            self._landed()
            return
        self._animation.setDuration(420 if back else 150)
        self._animation.setEasingCurve(
            QEasingCurve.Type.OutBack if back else QEasingCurve.Type.OutCubic
        )
        self._animation.setStartValue(self.runner.pos())
        self._animation.setEndValue(where)
        self._animation.start()

    def _press(self) -> None:
        enabled = self.target.isEnabled()
        if enabled:
            if self.on_press is not None:
                self.on_press()  # the experiments ask first (the skip survey)
            else:
                self.target.click()
        self.escapes = 0
        self.tired_until = 0.0
        said = "" if enabled else t("Nothing to skip 🙃")
        self.runner.set_bubble(said)
        if said:
            QTimer.singleShot(1800, lambda: self._unsay(said))
        self._go_home(animate=True)

    def say(self, text: str, ms: int = 2600) -> None:
        """Show `text` in the bubble for a while."""
        self.runner.set_bubble(text)
        QTimer.singleShot(ms, lambda: self._unsay(text))

    def _unsay(self, text: str) -> None:
        if shiboken6.isValid(self.runner) and self.runner.bubble == text:
            self.runner.set_bubble("")

    def _landed(self) -> None:
        if not self.away:
            self._ghost(False)

    def _ghost(self, on: bool) -> None:
        """Hide the shadow that a drawn look paints under the real button while it is away."""
        if not shiboken6.isValid(self.target) or bool(self.target.property("lk_ghost")) == on:
            return
        self.target.setProperty("lk_ghost", on)
        parent = self.target.parentWidget()
        while parent is not None:
            parent.update()
            parent = parent.parentWidget()

    # following the real button

    def _grab(self) -> None:
        """Take a picture of the real button as it looks now (without the hiding effect)."""
        self._effect.setEnabled(False)
        picture = self.target.grab()
        self._effect.setEnabled(True)
        self.runner.set_picture(picture, self.target.size())
        self.runner.setVisible(self.target.isVisible() and not self.target.size().isEmpty())

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        kind = event.type()
        if self.stopped:
            return False
        if (
            watched is self.target
            and kind
            in (
                QEvent.Type.Resize,
                QEvent.Type.Show,
                QEvent.Type.Hide,
                QEvent.Type.EnabledChange,
                QEvent.Type.StyleChange,
            )
        ) or (
            kind in (QEvent.Type.Move, QEvent.Type.Resize, QEvent.Type.LayoutRequest)
            and (not self.away)
        ):
            QTimer.singleShot(0, self._refresh)
        return False

    def _refresh(self) -> None:
        if self.stopped or not shiboken6.isValid(self) or not shiboken6.isValid(self.target):
            return
        self._grab()
        if not self.away and self._animation.state() != QPropertyAnimation.State.Running:
            self.runner.move(self.home())
        elif self.away:
            # keep it inside the room after the window got smaller
            room = self._room()
            pos = self.runner.pos()
            x = max(room.left(), min(pos.x(), room.right() - self.runner.width()))
            y = max(room.top(), min(pos.y(), room.bottom() - self.runner.height()))
            if QPoint(x, y) != pos:
                self.runner.move(x, y)
        self.runner.raise_()

    def stop(self) -> None:
        """Give the button back its usual self."""
        self.stopped = True
        self._watch.stop()
        self._animation.stop()
        if shiboken6.isValid(self.target):
            self.target.removeEventFilter(self)
            self._ghost(False)
            if shiboken6.isValid(self._effect):
                shiboken6.delete(self._effect)  # the button shows again
            self.target.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
        if shiboken6.isValid(self.area):
            self.area.removeEventFilter(self)
        self.runner.deleteLater()
        self.deleteLater()


# ----- the chewing-gum track bar -----


class GumOverlay(QWidget):
    """Draws the gum stretched between the bar's handle and the mouse, over the bar.

    It sits on the bar's parent, a bit larger than the bar (the gum sags below it), and lets
    the mouse through to the bar, which does the work (PickSlider's gum mode).
    """

    SAG_ROOM = 22

    def __init__(self, slider: PickSlider) -> None:
        parent = slider.parentWidget()
        super().__init__(parent)
        self.slider = slider
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._spring_from: float | None = None  # the pull's x when let go
        self._spring_started = 0.0
        self._spring = QTimer(self)
        self._spring.setInterval(16)
        self._spring.timeout.connect(self.update)
        slider.gum_moved.connect(self._follow)
        slider.gum_released.connect(self._released)
        slider.installEventFilter(self)
        self._follow()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() in (
            QEvent.Type.Move,
            QEvent.Type.Resize,
            QEvent.Type.Show,
            QEvent.Type.Hide,
            QEvent.Type.ParentChange,
        ):
            QTimer.singleShot(0, self._follow)
        return False

    def _follow(self) -> None:
        if not shiboken6.isValid(self) or not shiboken6.isValid(self.slider):
            return
        if self.slider.parentWidget() is not self.parentWidget():
            self.setParent(self.slider.parentWidget())
        rect = self.slider.geometry().adjusted(0, -6, 0, self.SAG_ROOM)
        self.setGeometry(rect)
        self.setVisible(self.slider.isVisible())
        self.raise_()
        self.update()

    def _released(self, pull_x: float) -> None:
        self._spring_from = pull_x
        self._spring_started = time.monotonic()
        self._spring.start()
        self.update()

    def pull_x(self) -> float | None:
        """Where the gum's far end is now (in the bar's coordinates), or None (no gum)."""
        pulled = self.slider.gum_pull
        if pulled is not None:
            return pulled
        if self._spring_from is None:
            return None
        elapsed = (time.monotonic() - self._spring_started) * 1000
        if elapsed >= GUM_SPRING_MS:
            self._spring_from = None
            self._spring.stop()
            return None
        handle = self.slider.x_of(self.slider.value())
        share = elapsed / GUM_SPRING_MS
        # a damped spring back to the handle, overshooting a little
        wobble = math.cos(share * math.pi * 2.5) * math.exp(-4.5 * share)
        return handle + (self._spring_from - handle) * wobble

    def paintEvent(self, event: QPaintEvent) -> None:
        far = self.pull_x()
        if far is None:
            return
        handle = self.slider.x_of(self.slider.value())
        y = self.slider.height() / 2 + 6  # the bar's middle, in this widget
        stretch = abs(far - handle)
        if stretch < 2:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        thick = max(2.5, 11.0 - stretch / 35.0)
        sag = min(self.SAG_ROOM - 4.0, stretch * 0.07)
        middle = (handle + far) / 2
        path = QPainterPath(QPointF(handle, y))
        path.quadTo(QPointF(middle, y + sag * 2), QPointF(far, y))
        painter.setPen(
            QPen(QColor(GUM_DARK), thick + 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        )
        painter.drawPath(path)
        painter.setPen(QPen(QColor(GUM), thick, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawPath(path)
        painter.setPen(QPen(QColor(GUM_DARK), 1.5))
        painter.setBrush(QColor(GUM))
        blob = thick / 2 + 4
        painter.drawEllipse(QPointF(handle, y), blob, blob)
        painter.drawEllipse(QPointF(far, y), blob * 0.8, blob * 0.8)
        painter.end()


# ----- putting it on the playback card -----


class PanelExperiment(QObject):
    """Turns the experiments on and off on one playback card as the box is ticked."""

    def __init__(self, panel: PlaybackPanel) -> None:
        super().__init__(panel)
        self.panel = panel
        self.runaway: Runaway | None = None
        self.gum: GumOverlay | None = None
        self.lab: QWidget | None = None
        self.survey: QWidget | None = None  # the skip survey, while it is open
        # the starred way, drawn in place of the volume slider (in panel.way_card)
        self.main_way: QWidget | None = None
        panel.volume_label.installEventFilter(self)
        state.changed.connect(self.apply)
        state.favorite_changed.connect(self._favorite_changed)
        # after the window has placed everything (a skin's look moves the widgets around)
        QTimer.singleShot(0, lambda: self.apply(enabled()))

    def apply(self, on: bool) -> None:
        if not shiboken6.isValid(self) or not shiboken6.isValid(self.panel):
            return
        panel = self.panel
        label = panel.volume_label
        label.setCursor(Qt.CursorShape.PointingHandCursor if on else Qt.CursorShape.ArrowCursor)
        self._tip()
        panel.seek.gum = on
        if on:
            if self.runaway is None:
                self.runaway = Runaway(panel.next, panel)
                self.runaway.on_press = self.ask_why
            if self.gum is None:
                self.gum = GumOverlay(panel.seek)
        else:
            if self.runaway is not None:
                self.runaway.stop()
                self.runaway = None
            if self.gum is not None:
                self.gum.deleteLater()
                self.gum = None
            self.close_lab()
            self.close_survey()
            if panel.offline_volume is not None:
                panel.forget_offline_volume()  # an odd way's level isn't kept once they're off
        self._place_main_way()

    def _favorite_changed(self, _name: str) -> None:
        self._tip()
        self._place_main_way()

    def _place_main_way(self) -> None:
        """The starred way stands in place of the volume slider (while the experiments are on)."""
        if not shiboken6.isValid(self) or not shiboken6.isValid(self.panel):
            return
        from .lab import WayHost, main_gadget

        panel = self.panel
        name = main_gadget() if enabled() else None
        way = self.main_way
        if way is not None and shiboken6.isValid(way) and getattr(way, "name", None) == name:
            return
        if way is not None:
            if shiboken6.isValid(way):
                way.hide()
                way.setParent(None)
                way.deleteLater()
            self.main_way = None
        card = panel.way_card
        if name is None:
            card.hide()
            panel.volume.show()
        else:
            host = WayHost(panel, name)
            layout = card.layout()
            assert isinstance(layout, QBoxLayout)  # the panel's QVBoxLayout
            layout.addWidget(host, alignment=Qt.AlignmentFlag.AlignHCenter)
            self.main_way = host
            panel.volume.hide()
            card.show()
            host.show()
        _relayout_up(card)
        # the way's card is wider than a slider: the window may have to grow to show all of it
        fit = getattr(card.window(), "_fit", None)
        if isinstance(fit, WindowFit):
            fit.refit_later()

    def _tip(self) -> None:
        """The volume's hint while the odd ways are on, with the starred one."""
        if not shiboken6.isValid(self) or not shiboken6.isValid(self.panel):
            return
        from .lab import favorite_title

        tip = "🧪 " + odd_ways() if enabled() else ""
        main = favorite_title()
        if tip and main:
            tip += "\n★ " + main
        self.panel.volume_label.setToolTip(tip)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if (
            event.type() == QEvent.Type.MouseButtonRelease
            and enabled()
            and isinstance(event, QMouseEvent)
            and event.button() == Qt.MouseButton.LeftButton
        ):
            self.open_lab()
            return True
        return False

    def open_lab(self) -> QWidget:
        """Show the volume lab next to the volume (one per card)."""
        from .lab import VolumeLab

        lab = self.lab
        if lab is None or not shiboken6.isValid(lab):
            lab = VolumeLab(self.panel)
            self.lab = lab
            lab.place_near(self.panel.volume_label)
        lab.show()
        lab.raise_()
        lab.activateWindow()
        return lab

    def close_lab(self) -> None:
        if self.lab is not None and shiboken6.isValid(self.lab):
            self.lab.close()
        self.lab = None

    # the skip survey

    def ask_why(self) -> QWidget:
        """Next was pressed: a survey first, and the song is skipped once it is sent."""
        from .survey import SkipSurvey, current_track

        survey = self.survey
        if survey is None or not shiboken6.isValid(survey):
            survey = SkipSurvey(self.panel)
            asked_about = current_track(self.panel)
            survey.finished.connect(lambda sent: self._survey_done(sent, asked_about))
            survey.place_near(self.panel.next)
            self.survey = survey
        survey.show()
        survey.raise_()
        survey.activateWindow()
        return survey

    def _survey_done(self, sent: bool, asked_about: str) -> None:
        from .survey import current_track

        self.survey = None
        if not shiboken6.isValid(self) or not shiboken6.isValid(self.panel):
            return
        runaway = self.runaway
        if not sent:
            said = t("Fine, the song stays 🎶")
        elif current_track(self.panel) != asked_about or not self.panel.next.isEnabled():
            said = t("The song ended by itself meanwhile 🙃")  # don't skip the next one
        else:
            self.panel.next.click()
            said = t("Thank you! Your answers are very important to us 🙃")
        if runaway is not None and shiboken6.isValid(runaway.runner):
            runaway.say(said)

    def close_survey(self) -> None:
        if self.survey is not None and shiboken6.isValid(self.survey):
            self.survey.close()
        self.survey = None


def _relayout_up(widget: QWidget) -> None:
    """Lay the window out again from `widget` up to its page (a drawn look places by hand)."""
    parent: QWidget | None = widget.parentWidget()
    while parent is not None:
        layout = parent.layout()
        if layout is not None:
            layout.invalidate()
        parent.updateGeometry()
        parent.update()
        if parent.objectName() == "page" or parent.isWindow():
            break
        parent = parent.parentWidget()


def attach(panel: PlaybackPanel) -> PanelExperiment:
    return PanelExperiment(panel)


def on_toggle(save: Callable[[bool], None]) -> Callable[[bool], None]:
    """What a window's box does when ticked: switch now and remember it (save writes .env)."""

    def toggled(on: bool) -> None:
        set_enabled(on)
        save(on)

    return toggled
