"""The odd volume window of the experimental version: twenty-one absurd ways to set the volume.

A small window of its own (it can be dragged and shaken, which the spirit level needs), with
one tab per gadget. Each gadget only says what level it wants (`wanted`); the playback card
takes it, quieter at once and louder slowly (see experiment.RAMP_STEP), so nothing jumps to
full volume in an instant.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import shiboken6
from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QCloseEvent,
    QColor,
    QFont,
    QFontMetrics,
    QHideEvent,
    QKeyEvent,
    QMouseEvent,
    QMoveEvent,
    QPainter,
    QPaintEvent,
    QPen,
    QShowEvent,
)
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ...core.i18n import t
from .. import theme
from . import switch
from .awkward import Checkboxes, Helper, HideAndSeek, Pendulum, PlusMinus
from .exchange import Exchange
from .farm import Farm
from .gadget import GADGET_H, GADGET_W, REFRESH_MS, Gadget
from .games import Dice, Gallery, Haggle, Scales, Slots
from .switch import odd_ways as odd_ways_tip
from .torments import Captcha, Installer, Words
from .toys import Binary, Catapult, Dial, Roulette, Snake, SpiritLevel

if TYPE_CHECKING:
    from ..playback import PlaybackPanel


# ----- the lab window -----

GADGETS: tuple[tuple[str, str], ...] = (
    ("roulette", "🎰"),
    ("catapult", "🏹"),
    ("binary", "💾"),
    ("dial", "☎"),
    ("level", "🫧"),
    ("snake", "🐍"),
    ("captcha", "🤖"),
    ("gallery", "🎯"),
    ("dice", "🎲"),
    ("slots", "🍒"),
    ("scales", "⚖"),
    ("haggle", "🧔"),
    ("words", "✍"),
    ("installer", "💿"),
    ("exchange", "📈"),
    ("farm", "🌾"),
    ("plusminus", "➕"),
    ("pendulum", "🕰"),
    ("hide", "🙈"),
    ("helper", "🙋"),
    ("boxes", "☑"),
)
TAB_COLUMNS = 7  # the tabs come in three rows
# The tab last opened (kept while the program runs).
_last_tab = "roulette"


def gadget_title(name: str) -> str:
    titles = {
        "roulette": t("Roulette"),
        "catapult": t("Catapult"),
        "binary": t("Binary"),
        "dial": t("Dial"),
        "level": t("Level"),
        "snake": t("Snake"),
        "captcha": t("Captcha"),
        "gallery": t("Shooting gallery"),
        "dice": t("Dice"),
        "slots": t("Slots"),
        "scales": t("Scales"),
        "haggle": t("Haggling"),
        "words": t("In words"),
        "installer": t("Installer"),
        "exchange": t("Exchange"),
        "farm": t("Farm"),
        "plusminus": t("Plus and minus"),
        "pendulum": t("Pendulum"),
        "hide": t("Hide and seek"),
        "helper": t("Helper"),
        "boxes": t("Checkboxes"),
    }
    return titles[name]


def main_gadget() -> str | None:
    """The odd way marked with a star, if it is one of the lab's."""
    name = switch.favorite()
    return name if name in {gadget for gadget, _ in GADGETS} else None


def favorite_title() -> str:
    name = main_gadget()
    return gadget_title(name) if name else ""


def tab_order() -> list[str]:
    """The tabs in their places: the starred one first, the others as in GADGETS."""
    names = [name for name, _ in GADGETS]
    main = main_gadget()
    return [main, *(name for name in names if name != main)] if main else names


def make_gadget(name: str) -> Gadget:
    kinds: dict[str, type[Gadget]] = {
        "roulette": Roulette,
        "catapult": Catapult,
        "binary": Binary,
        "dial": Dial,
        "level": SpiritLevel,
        "snake": Snake,
        "captcha": Captcha,
        "gallery": Gallery,
        "dice": Dice,
        "slots": Slots,
        "scales": Scales,
        "haggle": Haggle,
        "words": Words,
        "installer": Installer,
        "exchange": Exchange,
        "farm": Farm,
        "plusminus": PlusMinus,
        "pendulum": Pendulum,
        "hide": HideAndSeek,
        "helper": Helper,
        "boxes": Checkboxes,
    }
    return kinds[name]()


def lab_style() -> str:
    """The look of the odd ways' window, and of the starred way in the main window."""
    accent = theme.ACCENT
    return f"""
        QLabel {{ color: {theme.TEXT}; background: transparent; }}
        QLabel#labTitle {{ font-size: 17px; font-weight: 700; }}
        QLabel#labLevel {{ color: {accent}; font-size: 22px; font-weight: 800; }}
        QLabel#labStatus {{ color: {theme.TEXT}; font-size: 13px; }}
        QLabel#labSafety, QLabel#labMuted {{ color: {theme.MUTED}; font-size: 12px; }}
        QLabel#labBig {{ font-size: 34px; font-weight: 800; }}
        QPushButton#labTab {{
            background: transparent; color: {theme.MUTED}; border: 1px solid {theme.BORDER};
            border-radius: 10px; font-size: 11px; padding: 0px;
        }}
        QPushButton#labTab:hover {{ border-color: {accent}; color: {theme.TEXT}; }}
        QPushButton#labTab:checked {{
            background: {accent}; color: #ffffff; border-color: {accent};
        }}
        QPushButton#labStar {{
            background: transparent; color: {theme.AMBER}; border: none; font-size: 22px;
            padding: 0px;
        }}
        QPushButton#labStar:hover {{ color: {accent}; }}
        QPushButton#labLink {{
            background: transparent; color: {accent}; border: none; font-size: 13px;
            padding: 2px 0px; text-align: left;
        }}
        QPushButton#labLink:hover {{ text-decoration: underline; }}
        QPushButton#labAction {{
            background: {accent}; color: #ffffff; border: none; border-radius: 10px;
            font-size: 15px; font-weight: 700; padding: 8px 16px;
        }}
        QPushButton#labAction:disabled {{ background: {theme.BORDER}; color: {theme.MUTED}; }}
        QPushButton#labPlain {{
            background: transparent; color: {theme.MUTED}; border: 1px solid {theme.BORDER};
            border-radius: 10px; font-size: 13px; padding: 6px 14px;
        }}
        QPushButton#labPlain:checked {{
            border: 2px solid {accent}; color: {theme.TEXT}; font-weight: 700;
        }}
        QLineEdit {{
            background: {theme.BG_INPUT}; color: {theme.TEXT}; border: 1px solid {theme.BORDER};
            border-radius: 8px; font-size: 18px; padding: 6px 10px;
        }}
        """


def panel_level(panel: PlaybackPanel) -> int:
    """The level to show: the one waiting for the bot, or the bot's."""
    waiting = panel.offline_volume
    return waiting if waiting is not None else panel.volume.value()


def _show_on(gadget: Gadget, panel: PlaybackPanel) -> None:
    """Show a way the volume now; once it rests (no louder level on its way), let the way take
    it as its own, so a minus or a sale never starts from a level the bot no longer has."""
    level = panel_level(panel)
    if gadget.volume != level:
        gadget.show_volume(level)
    if not panel.ramping:
        gadget.follow(level)


def usual_slider_link() -> QPushButton:
    """A link that takes the star off, which brings the usual volume slider back."""
    link = QPushButton("↩ " + t("Usual slider back"))
    link.setObjectName("labLink")
    link.setCursor(Qt.CursorShape.PointingHandCursor)
    link.setToolTip(t("Takes the star off: the usual volume slider comes back."))
    link.clicked.connect(lambda: switch.set_favorite(""))
    return link


class CloseButton(QPushButton):
    """A round button with a drawn cross: it shows the same with any font (a ✕ letter may not)."""

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("labClose")
        self.setToolTip(t("Close (Esc)"))
        self.setAccessibleName(t("Close"))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(32, 32)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        hover = self.underMouse() or self.isDown()
        p.setPen(QPen(QColor(theme.RED if hover else theme.BORDER), 1.5))
        p.setBrush(QColor(theme.RED if hover else theme.BG_INPUT))
        p.drawEllipse(QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5))
        pen = QPen(QColor("#ffffff" if hover else theme.TEXT), 2.2)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        middle = QRectF(self.rect()).center()
        arm = 6.0
        p.drawLine(middle + QPointF(-arm, -arm), middle + QPointF(arm, arm))
        p.drawLine(middle + QPointF(-arm, arm), middle + QPointF(arm, -arm))
        p.end()


class VolumeLab(QWidget):
    """The lab: a small window over the main one, with a tab for each gadget."""

    def __init__(self, panel: PlaybackPanel) -> None:
        super().__init__(panel, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint)
        self.panel = panel
        self.setObjectName("volumeLab")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.setWindowTitle("🧪")
        self._drag: QPoint | None = None
        self._window_pos: QPoint | None = None
        self._told_waiting = False
        self._style()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 14)
        layout.setSpacing(8)
        head = QHBoxLayout()
        head.setSpacing(10)
        self.title = QLabel("🧪")  # no name: only the flask and the level
        self.title.setObjectName("labTitle")
        head.addWidget(self.title, stretch=1)
        self.star = QPushButton()
        self.star.setObjectName("labStar")
        self.star.setCursor(Qt.CursorShape.PointingHandCursor)
        self.star.setFixedSize(34, 34)
        self.star.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.star.clicked.connect(self._toggle_star)
        head.addWidget(self.star)
        self.level_label = QLabel()
        self.level_label.setObjectName("labLevel")
        self.level_label.setToolTip(t("The bot's volume now"))
        head.addWidget(self.level_label)
        self.close_button = CloseButton()
        self.close_button.clicked.connect(self.close)
        head.addWidget(self.close_button)
        layout.addLayout(head)

        tabs = QGridLayout()
        tabs.setSpacing(2)
        self._grid = tabs
        self.tabs = QButtonGroup(self)
        self.tabs.setExclusive(True)
        self.stack = QStackedWidget()
        self.stack.setFixedSize(GADGET_W, GADGET_H)
        self.gadgets: dict[str, Gadget] = {}
        for index, (name, _icon) in enumerate(GADGETS):
            tab = QPushButton()
            tab.setObjectName("labTab")
            tab.setCheckable(True)
            tab.setCursor(Qt.CursorShape.PointingHandCursor)
            tab.setFixedSize((GADGET_W - 2 * (TAB_COLUMNS - 1)) // TAB_COLUMNS, 46)
            tab.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self.tabs.addButton(tab, index)
            gadget = make_gadget(name)
            gadget.wanted.connect(self._wanted)
            gadget.said.connect(self._say)
            self.gadgets[name] = gadget
            self.stack.addWidget(gadget)
        self._place_tabs()
        layout.addLayout(tabs)
        layout.addWidget(self.stack)
        self.status = QLabel()
        self.status.setObjectName("labStatus")
        self.status.setWordWrap(True)
        self.status.setMinimumHeight(36)
        self.status.setMaximumWidth(GADGET_W)
        layout.addWidget(self.status)
        self.safety = QLabel("🛡 " + t("Louder only goes up smoothly, at most 30% a second."))
        self.safety.setObjectName("labSafety")
        layout.addWidget(self.safety)
        links = QHBoxLayout()
        links.setSpacing(16)
        self.usual = usual_slider_link()
        links.addWidget(self.usual)
        links.addStretch(1)
        layout.addLayout(links)
        self.tabs.idClicked.connect(self._open_index)

        self._refresh = QTimer(self)
        self._refresh.setInterval(REFRESH_MS)
        self._refresh.timeout.connect(self._show_level)
        self._refresh.start()
        self._main = panel.window()
        self._main.installEventFilter(self)
        self._window_pos = self._main.pos()
        switch.state.favorite_changed.connect(self._favorite_changed)
        self._show_level()
        # the starred way is the main one: it opens first
        self.open(main_gadget() or _last_tab)
        self._fit_tabs()
        self._show_links()
        self.adjustSize()

    def _show_links(self) -> None:
        self.usual.setVisible(main_gadget() is not None)

    def _place_tabs(self) -> None:
        """Put the tabs in tab_order(); the starred one gets a ★."""
        names = [name for name, _ in GADGETS]
        icons = dict(GADGETS)
        main = main_gadget()
        for place, name in enumerate(tab_order()):
            tab = self.tabs.button(names.index(name))
            if tab is None:
                continue
            star = "★ " if name == main else ""
            tab.setText(f"{star}{icons[name]}\n{gadget_title(name)}")
            self._grid.removeWidget(tab)
            self._grid.addWidget(tab, *divmod(place, TAB_COLUMNS))

    def _toggle_star(self) -> None:
        name = self.current_name()
        switch.set_favorite("" if switch.favorite() == name else name)

    def _favorite_changed(self, _name: str) -> None:
        if not shiboken6.isValid(self):
            return
        self._place_tabs()
        self._show_star()
        self._show_links()
        main = main_gadget()
        if main:
            self._say(
                t(
                    "★ {name} now stands in place of the volume slider in the main window.",
                    name=gadget_title(main),
                )
            )
        else:
            self._say(t("The usual volume slider is back."))

    def _show_star(self) -> None:
        if self.current_name() == main_gadget():
            self.star.setText("★")
            self.star.setToolTip(
                t("The main way, in place of the volume slider. Press to take the star off")
            )
        else:
            self.star.setText("☆")
            self.star.setToolTip(t("Make it the main way: it takes the place of the volume slider"))

    def _fit_tabs(self) -> None:
        """Make a tab's title smaller when it does not fit (a wide skin font, a long word)."""
        for tab in self.tabs.buttons():
            room = tab.width() - 6
            title = tab.text().split("\n")[-1]
            for size in (11, 10, 9, 8):
                font = QFont(tab.font())
                font.setPixelSize(size)
                if QFontMetrics(font).horizontalAdvance(title) <= room:
                    break
            if size != 11:
                tab.setStyleSheet(f"font-size: {size}px;")

    def _style(self) -> None:
        self.setStyleSheet(lab_style())

    # the tabs

    def current(self) -> Gadget:
        widget = self.stack.currentWidget()
        assert isinstance(widget, Gadget)
        return widget

    def current_name(self) -> str:
        return GADGETS[max(0, self.stack.currentIndex())][0]

    def open(self, name: str) -> Gadget:
        global _last_tab
        names = [gadget for gadget, _ in GADGETS]
        index = names.index(name) if name in names else 0
        if self.stack.currentIndex() == index and self.status.text():
            # The open tab clicked again: the way goes on as it is (starting it again dropped
            # what it was in the middle of, such as boxes ticked but not yet applied).
            return self.current()
        self.current().stopped()
        self.stack.setCurrentIndex(index)
        button = self.tabs.button(index)
        if button is not None:
            button.setChecked(True)
        gadget = self.current()
        _last_tab = names[index]
        gadget.show_volume(self._level())
        self.status.setText(gadget.hint())
        self._show_star()
        gadget.started()
        return gadget

    def _open_index(self, index: int) -> None:
        self.open(GADGETS[index][0])

    # the volume

    def _level(self) -> int:
        return panel_level(self.panel)

    def _show_level(self) -> None:
        if not shiboken6.isValid(self.panel):
            return
        tip = t("The bot's volume now")
        if self.panel.volume_ready:
            text = f"{self._level()}%{' ↑' if self.panel.ramping else ''}"
        elif self.panel.offline_volume is not None:
            text = f"{self._level()}% ⏳"
            tip = t("Waits for the bot: it gets this level as soon as it runs on this computer.")
        else:
            text = "—"
        self.level_label.setText(text)
        self.level_label.setToolTip(tip)
        _show_on(self.current(), self.panel)

    def _wanted(self, value: int) -> None:
        if not self.panel.experiment_volume(value) and not self._told_waiting:
            self._told_waiting = True  # once; then the ⏳ next to the level says it
            self._say(
                t(
                    "Saved {value}%: the bot gets it as soon as it runs on this computer.",
                    value=self._level(),
                )
            )
        self._show_level()

    def _say(self, text: str) -> None:
        self.status.setText(text)

    # the window

    def place_near(self, widget: QWidget) -> None:
        """Open beside `widget` (the volume), inside the screen."""
        self.adjustSize()
        size = self.sizeHint().expandedTo(self.size())
        spot = widget.mapToGlobal(QPoint(widget.width() // 2, widget.height() + 12))
        x = spot.x() - size.width() // 2
        y = spot.y()
        screen = widget.screen() or QApplication.primaryScreen()
        if screen is not None:
            room = screen.availableGeometry()
            if y + size.height() > room.bottom():
                y = widget.mapToGlobal(QPoint(0, 0)).y() - size.height() - 12
            x = max(room.left(), min(x, room.right() - size.width()))
            y = max(room.top(), min(y, room.bottom() - size.height()))
        self.move(x, y)

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(theme.ACCENT), 2))
        p.setBrush(QColor(theme.BG_CARD))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 18, 18)
        p.end()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and event.position().y() < 48:
            self._drag = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag is not None:
            self.move(event.globalPosition().toPoint() - self._drag)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag = None

    def moveEvent(self, event: QMoveEvent) -> None:
        super().moveEvent(event)
        if self.isVisible():
            delta = event.pos() - event.oldPos()
            self.current().window_moved(delta.x(), delta.y())

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self._main and event.type() == QEvent.Type.Move:
            now = self._main.pos()
            if self._window_pos is not None and self.isVisible():
                delta = now - self._window_pos
                self.current().window_moved(delta.x(), delta.y())
            self._window_pos = now
        return False

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.close()
            return
        super().keyPressEvent(event)

    def closeEvent(self, event: QCloseEvent) -> None:
        for gadget in self.gadgets.values():
            gadget.stopped()
        self._refresh.stop()
        if shiboken6.isValid(self._main):
            self._main.removeEventFilter(self)
        super().closeEvent(event)


WAY_PAD = 12  # the starred way's card: room around it


class WayHost(QWidget):
    """The starred way, drawn in the main window in place of the volume slider, working there.

    Like the window's tab, but on its own: a line with its name, the way itself, and what it
    says. "All ways" opens the window; "Usual slider back" takes the star off.
    """

    def __init__(self, panel: PlaybackPanel, name: str) -> None:
        super().__init__()
        self.panel = panel
        self.name = name
        self.setObjectName("wayHost")
        self._told_waiting = False
        self.setStyleSheet(lab_style())
        layout = QVBoxLayout(self)
        layout.setContentsMargins(WAY_PAD, 10, WAY_PAD, 8)
        layout.setSpacing(6)
        self.title = QLabel(f"★ {dict(GADGETS)[name]} {gadget_title(name)}")
        self.title.setObjectName("labTitle")
        self.title.setToolTip(t("The main way to set the volume, in place of the slider"))
        layout.addWidget(self.title)
        self.gadget = make_gadget(name)
        self.gadget.setFixedSize(GADGET_W, GADGET_H)
        self.gadget.wanted.connect(self._wanted)
        self.gadget.said.connect(self._say)
        layout.addWidget(self.gadget, alignment=Qt.AlignmentFlag.AlignHCenter)
        self.status = QLabel(self.gadget.hint())
        self.status.setObjectName("labStatus")
        self.status.setWordWrap(True)
        self.status.setFixedWidth(GADGET_W)
        self.status.setMinimumHeight(34)
        layout.addWidget(self.status)
        links = QHBoxLayout()
        links.setSpacing(18)
        self.all_ways = QPushButton("🧪 " + t("All ways"))
        self.all_ways.setObjectName("labLink")
        self.all_ways.setCursor(Qt.CursorShape.PointingHandCursor)
        self.all_ways.setToolTip(odd_ways_tip())
        self.all_ways.clicked.connect(self._all_ways)
        links.addWidget(self.all_ways)
        self.usual = usual_slider_link()
        links.addWidget(self.usual)
        links.addStretch(1)
        layout.addLayout(links)
        self.setFixedWidth(GADGET_W + 2 * WAY_PAD)
        self._refresh = QTimer(self)
        self._refresh.setInterval(REFRESH_MS)
        self._refresh.timeout.connect(self._show_level)
        self._main: QWidget | None = None
        self._window_pos: QPoint | None = None
        self._running = False

    def paintEvent(self, event: QPaintEvent) -> None:
        # its own card, so it reads well over any picture behind it
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(theme.BORDER), 1))
        p.setBrush(QColor(theme.BG_CARD))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 14, 14)
        p.end()

    # shown or not

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        if self._running:
            return
        self._running = True
        main = self.window()
        if main is not self and main is not self._main:
            if self._main is not None and shiboken6.isValid(self._main):
                self._main.removeEventFilter(self)
            self._main = main
            main.installEventFilter(self)
            self._window_pos = main.pos()
        self.gadget.show_volume(self._level())
        had_focus = QApplication.focusWidget()
        self.gadget.started()
        # A way that types (the snake, words, the captcha) takes the keyboard as it starts: in
        # the main window that must not pull it away from where someone was typing (the
        # search field) each time the page shows again.
        now = QApplication.focusWidget()
        if (
            had_focus is not None
            and shiboken6.isValid(had_focus)
            and now is not had_focus
            and not self.isAncestorOf(had_focus)
        ):
            had_focus.setFocus()
        self._refresh.start()

    def hideEvent(self, event: QHideEvent) -> None:
        super().hideEvent(event)
        self.stop()

    def stop(self) -> None:
        if not self._running:
            return
        self._running = False
        self._refresh.stop()
        self.gadget.stopped()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self._main and event.type() == QEvent.Type.Move and self._main is not None:
            now = self._main.pos()
            if self._window_pos is not None and self._running:
                delta = now - self._window_pos
                self.gadget.window_moved(delta.x(), delta.y())
            self._window_pos = now
        return False

    # the volume

    def _level(self) -> int:
        return panel_level(self.panel)

    def _show_level(self) -> None:
        if not shiboken6.isValid(self.panel):
            return
        _show_on(self.gadget, self.panel)

    def _wanted(self, value: int) -> None:
        if not self.panel.experiment_volume(value) and not self._told_waiting:
            self._told_waiting = True
            self._say(
                t(
                    "Saved {value}%: the bot gets it as soon as it runs on this computer.",
                    value=self._level(),
                )
            )
        self._show_level()

    def _say(self, text: str) -> None:
        self.status.setText(text)

    def _all_ways(self) -> None:
        experiment = getattr(self.panel, "experiment", None)
        if experiment is not None:
            experiment.open_lab()


__all__ = ["GADGETS", "VolumeLab", "WayHost"]
