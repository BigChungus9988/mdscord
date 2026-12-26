"""The parts of the main window's sidebar: menu buttons with icons, and the host card."""

import time

from PySide6.QtCore import QEvent, QPointF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QRadialGradient, QResizeEvent
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLayout, QPushButton, QVBoxLayout, QWidget

from ..core.i18n import t
from . import icons, theme
from .decor import Plate
from .widgets import StatusDot, label

NAV_ICON = 18
LED_RADIUS = 4.0


def menu_text(text: str) -> str:
    """A menu or section title as the skin writes it (some skins write them in capitals)."""
    return text.upper() if theme.decor("upper") else text


def nav_icon_colors() -> tuple[str, str]:
    """The icon colors of a menu button, normal and chosen."""
    return theme.color("navIcon", theme.MUTED), theme.color("navIconOn", theme.color("strong"))


class NavButton(QPushButton):
    """A sidebar menu button: an icon, its title, maybe a count on the right and a lamp."""

    def __init__(
        self, title: str, shape: str, *, checkable: bool = True, upper: bool = True
    ) -> None:
        super().__init__(menu_text(title) if upper else title)
        self.full_text = self.text()  # shown cut short with … when the sidebar is too narrow
        self.hint = ""  # the tooltip while the whole title shows
        self.setProperty("kind", "nav")
        self.setCheckable(checkable)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        normal, chosen = nav_icon_colors()
        self.setIcon(icons.icon(shape, normal, NAV_ICON, chosen))
        self.setIconSize(QSize(NAV_ICON, NAV_ICON))
        self.count = label("", role="navCount", wrap=False)
        self.count.setParent(self)
        self.count.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.count.hide()

    def set_count(self, count: int | None) -> None:
        self.count.setText("" if count is None else str(count))
        self.count.setVisible(count is not None)
        self.count.adjustSize()
        self._place_count()

    def _right_edge(self) -> int:
        """Where the count ends: before the lamp, if the skin has one."""
        return self.width() - (34 if self._lamp() else 14)

    def _lamp(self) -> bool:
        """Menu buttons get a lamp in some skins (not the setup link under them)."""
        return theme.decor("led") and self.property("kind") == "nav"

    def _place_count(self) -> None:
        self.count.move(
            self._right_edge() - self.count.width(), (self.height() - self.count.height()) // 2
        )

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._place_count()
        self._fit_text()

    def _fit_text(self) -> None:
        """Cut the title short with … rather than let it run under the count or the lamp."""
        self.ensurePolished()  # the style sheet's font, not the default one
        reserved = 14 + self.iconSize().width() + 8  # padding, the icon and the gap after it
        reserved += self.width() - self._right_edge() - 6
        if self.count.isVisible():
            reserved += self.count.width() + 8
        room = max(0, self.width() - reserved)
        metrics = self.fontMetrics()
        fits = metrics.horizontalAdvance(self.full_text) <= room
        shown = (
            self.full_text
            if fits
            else metrics.elidedText(self.full_text, Qt.TextElideMode.ElideRight, room)
        )
        if self.text() != shown:
            self.setText(shown)
        self.setToolTip(self.hint if fits else self.full_text)

    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        if not self._lamp():
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        center = QPointF(self.width() - 20, self.height() / 2)
        lit = self.isChecked()
        if lit:
            halo = QRadialGradient(center, LED_RADIUS * 3.2)
            halo.setColorAt(0, QColor(255, 180, 60, 170))
            halo.setColorAt(1, QColor(255, 180, 60, 0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(halo)
            painter.drawEllipse(center, LED_RADIUS * 3.2, LED_RADIUS * 3.2)
        painter.setPen(QColor(0, 0, 0, 120))
        painter.setBrush(QColor(theme.ACCENT) if lit else QColor("#3b2a1a"))
        painter.drawEllipse(center, LED_RADIUS, LED_RADIUS)
        painter.end()


class Sidebar(QWidget):
    """The sidebar: on a short window it leaves out the library links, the host card and its
    picture, least wanted first, rather than let the menu run over them."""

    def __init__(self) -> None:
        super().__init__()
        self.optional: list[
            list[QWidget]
        ] = []  # groups shown or left out together, most wanted first

    def set_layout(self, layout: QVBoxLayout) -> None:
        # The sidebar's own minimum (below) leaves the optional parts out, so the layout
        # must not raise it to everything's height again.
        layout.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
        self.setLayout(layout)

    def _need(self, group: list[QWidget]) -> int:
        layout = self.layout()
        spacing = max(0, layout.spacing()) if layout is not None else 0
        return sum(widget.sizeHint().height() + spacing for widget in group)

    def _bare_height(self) -> int:
        """The height of everything but the optional parts that show now."""
        layout = self.layout()
        if layout is None:
            return 0
        shown = [group for group in self.optional if not group[0].isHidden()]
        return layout.minimumSize().height() - sum(map(self._need, shown))

    def minimumSizeHint(self) -> QSize:
        hint = super().minimumSizeHint()
        return QSize(hint.width(), self._bare_height()) if self.optional else hint

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self.fit()

    def event(self, event: QEvent) -> bool:
        handled = super().event(event)
        if event.type() == QEvent.Type.LayoutRequest:
            self.fit()  # something inside showed or hid (the gift, a language change)
        return handled

    def fit(self) -> None:
        if self.layout() is None or not self.optional:
            return
        need = self._need
        room = self.height() - self._bare_height()
        changed = False
        for group in self.optional:
            fits = need(group) <= room
            if fits:
                room -= need(group)
            if fits == group[0].isHidden():
                changed = True
                for widget in group:
                    widget.setVisible(fits)
        layout = self.layout()
        if changed and layout is not None:
            layout.activate()  # place the rest now, not after the next turn of the event loop


def section_label(text: str) -> QLabel:
    return label(menu_text(text).upper(), role="sideSection", wrap=False)


def uptime(seconds: float) -> str:
    """How long the bot has been online, in hours and minutes ("2 h 14 min")."""
    minutes = int(seconds // 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return t("{hours} h {minutes} min", hours=hours, minutes=minutes)
    return t("{minutes} min", minutes=minutes)


def clock_uptime(seconds: float) -> str:
    whole = int(seconds)
    return f"{whole // 3600:02d}:{whole // 60 % 60:02d}:{whole % 60:02d}"


class HostCard(Plate):
    """Who hosts the bot and for how long it has been online, at the bottom of the sidebar."""

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("hostCard")
        self._since: float | None = None
        self._host = ""
        self.lcd = theme.decor("lcd")
        body = QVBoxLayout(self)
        body.setContentsMargins(14, 12, 14, 12)
        body.setSpacing(3)
        # The deck look: a label, the host on the plate and the time on a small display.
        # The others: a lamp and how long the bot is online, who hosts it and a note.
        self.caption = label(t("Host").upper(), role="hostCaption", wrap=False)
        body.addWidget(self.caption)
        top = QHBoxLayout()
        top.setSpacing(8)
        self.dot = StatusDot(9)
        top.addWidget(self.dot, alignment=Qt.AlignmentFlag.AlignVCenter)
        self.title = label("", role="hostName" if self.lcd else "hostTitle", wrap=False)
        top.addWidget(self.title, stretch=1)
        body.addLayout(top)
        self.line = label("", role="hostLine")
        body.addWidget(self.line)
        self.note = label(t("Friends see this name"), role="hostNote")
        body.addWidget(self.note)
        self.clock = QLabel("")
        self.clock.setObjectName("hostLcd")
        if self.lcd:
            body.addSpacing(4)
        body.addWidget(self.clock)
        for widget in (self.dot, self.line, self.note) if self.lcd else (self.caption, self.clock):
            widget.hide()
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._refresh)
        self._refresh()

    @property
    def online_since(self) -> float | None:
        return self._since

    def set_host(self, name: str) -> None:
        self._host = name
        self._refresh()

    def set_online(self, since: float | None) -> None:
        """When the bot came online (time.monotonic()), or None while it is off."""
        self._since = since
        if since is None:
            self._timer.stop()
        else:
            self._timer.start()
        self._refresh()

    def _refresh(self) -> None:
        online = self._since is not None
        seconds = time.monotonic() - self._since if self._since is not None else 0.0
        if self.lcd:
            host = t("{name} · this PC", name=self._host) if self._host else t("this PC")
            self.title.setText(host.upper())
            self.clock.setText(f"UP {clock_uptime(seconds)}" if online else "OFF")
            self.clock.setProperty("online", "true" if online else "")
            self.clock.style().unpolish(self.clock)
            self.clock.style().polish(self.clock)
            return
        self.dot.set_color(theme.GREEN if online else theme.GRAY)
        self.title.setText(
            t("Online {time}", time=uptime(seconds)) if online else t("The bot is off")
        )
        self.line.setText(t("You host it, {name}", name=self._host) if self._host else "")
        self.line.setVisible(bool(self._host))
        self.note.setVisible(bool(self._host))
