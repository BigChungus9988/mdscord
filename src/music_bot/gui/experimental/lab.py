"""The odd volume window of the experimental version: fourteen absurd ways to set the volume.

A small window of its own (it can be dragged and shaken, which the spirit level needs), with
one tab per gadget. Each gadget only says what level it wants (`wanted`); the playback card
takes it, quieter at once and louder slowly (see experiment.RAMP_STEP), so nothing jumps to
full volume in an instant.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import shiboken6
from PySide6.QtCore import QEvent, QObject, QPoint, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QCloseEvent,
    QColor,
    QFont,
    QFontMetrics,
    QKeyEvent,
    QMouseEvent,
    QMoveEvent,
    QPainter,
    QPaintEvent,
    QPen,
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
from .gadget import GADGET_H, GADGET_W, REFRESH_MS, Gadget
from .games import Dice, Gallery, Haggle, Scales, Slots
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
)
TAB_COLUMNS = 7  # the tabs come in two rows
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
    }
    return titles[name]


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
    }
    return kinds[name]()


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
        self._style()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 14)
        layout.setSpacing(8)
        head = QHBoxLayout()
        head.setSpacing(10)
        self.title = QLabel("🧪")  # no name: only the flask and the level
        self.title.setObjectName("labTitle")
        head.addWidget(self.title, stretch=1)
        self.level_label = QLabel()
        self.level_label.setObjectName("labLevel")
        self.level_label.setToolTip(t("The bot's volume now"))
        head.addWidget(self.level_label)
        close = QPushButton("✕")
        close.setObjectName("labClose")
        close.setToolTip(t("Close"))
        close.setCursor(Qt.CursorShape.PointingHandCursor)
        close.setFixedSize(30, 30)
        close.clicked.connect(self.close)
        head.addWidget(close)
        layout.addLayout(head)

        tabs = QGridLayout()
        tabs.setSpacing(2)
        self.tabs = QButtonGroup(self)
        self.tabs.setExclusive(True)
        self.stack = QStackedWidget()
        self.stack.setFixedSize(GADGET_W, GADGET_H)
        self.gadgets: dict[str, Gadget] = {}
        for index, (name, icon) in enumerate(GADGETS):
            tab = QPushButton(f"{icon}\n{gadget_title(name)}")
            tab.setObjectName("labTab")
            tab.setCheckable(True)
            tab.setCursor(Qt.CursorShape.PointingHandCursor)
            tab.setFixedSize((GADGET_W - 2 * (TAB_COLUMNS - 1)) // TAB_COLUMNS, 46)
            tab.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self.tabs.addButton(tab, index)
            tabs.addWidget(tab, *divmod(index, TAB_COLUMNS))
            gadget = make_gadget(name)
            gadget.wanted.connect(self._wanted)
            gadget.said.connect(self._say)
            self.gadgets[name] = gadget
            self.stack.addWidget(gadget)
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
        self.tabs.idClicked.connect(self._open_index)

        self._refresh = QTimer(self)
        self._refresh.setInterval(REFRESH_MS)
        self._refresh.timeout.connect(self._show_level)
        self._refresh.start()
        self._main = panel.window()
        self._main.installEventFilter(self)
        self._window_pos = self._main.pos()
        self._show_level()
        self.open(_last_tab)
        self._fit_tabs()
        self.adjustSize()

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
        accent = theme.ACCENT
        self.setStyleSheet(
            f"""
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
            QPushButton#labClose {{
                background: transparent; color: {theme.MUTED}; border: none; font-size: 16px;
            }}
            QPushButton#labClose:hover {{ color: {theme.TEXT}; }}
            QPushButton#labAction {{
                background: {accent}; color: #ffffff; border: none; border-radius: 10px;
                font-size: 15px; font-weight: 700; padding: 8px 16px;
            }}
            QPushButton#labAction:disabled {{ background: {theme.BORDER}; color: {theme.MUTED}; }}
            QPushButton#labPlain {{
                background: transparent; color: {theme.MUTED}; border: 1px solid {theme.BORDER};
                border-radius: 10px; font-size: 13px; padding: 6px 14px;
            }}
            QLineEdit {{
                background: {theme.BG_INPUT}; color: {theme.TEXT}; border: 1px solid {theme.BORDER};
                border-radius: 8px; font-size: 18px; padding: 6px 10px;
            }}
            """
        )

    # the tabs

    def current(self) -> Gadget:
        widget = self.stack.currentWidget()
        assert isinstance(widget, Gadget)
        return widget

    def open(self, name: str) -> Gadget:
        global _last_tab
        names = [gadget for gadget, _ in GADGETS]
        index = names.index(name) if name in names else 0
        if self.stack.currentIndex() != index or not self.status.text():
            self.current().stopped()
        self.stack.setCurrentIndex(index)
        button = self.tabs.button(index)
        if button is not None:
            button.setChecked(True)
        gadget = self.current()
        _last_tab = names[index]
        gadget.show_volume(self._level())
        self.status.setText(gadget.hint())
        gadget.started()
        return gadget

    def _open_index(self, index: int) -> None:
        self.open(GADGETS[index][0])

    # the volume

    def _level(self) -> int:
        return self.panel.volume.value()

    def _show_level(self) -> None:
        if not shiboken6.isValid(self.panel):
            return
        if self.panel.volume_ready:
            self.level_label.setText(f"{self._level()}%{' ↑' if self.panel.ramping else ''}")
        else:
            self.level_label.setText("—")
        gadget = self.current()
        if gadget.volume != self._level():
            gadget.show_volume(self._level())

    def _wanted(self, value: int) -> None:
        if not self.panel.experiment_volume(value):
            self._say(t("Start the music first: these set the volume of the bot playing here."))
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


__all__ = ["GADGETS", "VolumeLab"]
