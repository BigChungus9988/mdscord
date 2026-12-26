"""Small building blocks of the control window."""

from collections.abc import Callable
from typing import Literal

from PySide6.QtCore import QEvent, QObject, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QGuiApplication,
    QIcon,
    QImage,
    QPainter,
    QPaintEvent,
    QPixmap,
    QWheelEvent,
)
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLayout,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..core import i18n
from ..host import desktop
from . import theme
from .decor import Plate, paint_screws

ResultState = Literal["ok", "error", "warn", "busy", ""]


def restyle(widget: QWidget) -> None:
    """Re-apply the style sheet after a dynamic property has changed."""
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def label(text: str = "", *, role: str | None = None, wrap: bool = True) -> QLabel:
    widget = QLabel(text)
    widget.setWordWrap(wrap)
    if role:
        widget.setProperty("role", role)
    return widget


def button(text: str, *, kind: str | None = None) -> QPushButton:
    widget = QPushButton(text)
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    if kind:
        widget.setProperty("kind", kind)
    return widget


class StatusDot(QWidget):
    """A small colored circle that shows the state of the bot at a glance."""

    def __init__(self, size: int = 16) -> None:
        super().__init__()
        self.setFixedSize(size, size)
        self._color = QColor(theme.GRAY)

    def set_color(self, color: str) -> None:
        self._color = QColor(color)
        self.update()

    def color(self) -> str:
        return self._color.name()

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self._color)
        painter.drawEllipse(self.rect().adjusted(1, 1, -1, -1))
        painter.end()


class ResultLabel(QLabel):
    """A line of feedback under a form: green when it worked, red when it did not."""

    def __init__(self) -> None:
        super().__init__()
        self.setWordWrap(True)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.hide()

    def show_result(self, state: ResultState, text: str) -> None:
        self.setProperty("state", state)
        restyle(self)
        self.setText(text)
        self.setVisible(bool(text))


class Picker(QComboBox):
    """A drop-down list that the mouse wheel does not switch: the wheel over it scrolls the
    page, so that scrolling past it never picks another voice channel by accident. A click
    or the keyboard still pick."""

    def wheelEvent(self, event: QWheelEvent) -> None:
        event.ignore()  # the page under it scrolls instead


class Card(QFrame):
    """A rounded panel with an optional title."""

    def __init__(self, title: str | None = None) -> None:
        super().__init__()
        self.setObjectName("card")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(20, 18, 20, 18)
        self.body.setSpacing(12)
        if title:
            self.body.addWidget(label(title, role="cardTitle"))

    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        if theme.decor("screws") and self.objectName() == "card":
            painter = QPainter(self)
            paint_screws(self, painter)
            painter.end()


UNLIMITED = 16777215  # Qt's QWIDGETSIZE_MAX: no maximum size


def needed_width(window: QWidget, scroll: QScrollArea) -> int:
    """How wide the window must be for the cards in `scroll` to fit without being cut off
    (the scroll area never scrolls sideways). 0 until the window is on screen."""
    content = scroll.widget()
    if not window.isVisible() or content is None:
        return 0
    around = window.width() - scroll.viewport().width()
    bar = scroll.verticalScrollBar()
    if not bar.isVisible():
        around += bar.sizeHint().width()
    return around + content.minimumSizeHint().width()


def fit_window(
    window: QWidget, kind: str, *, resize: bool, fits: QScrollArea | None = None
) -> None:
    """Hold the window between the smallest and largest size of the current layout.

    With `resize` it also gets the layout's usual size (on opening, and when the layout is
    picked), centered on its screen. With `fits`, the smallest width is also wide enough for
    the cards in that scroll area (a long word in a language, or a large font). Sizes never
    go past the screen's free area.
    """
    (least_w, least_h), (usual_w, usual_h), most = theme.window_sizes(kind)
    if fits is not None:
        least_w = max(least_w, needed_width(window, fits))
        usual_w = max(usual_w, least_w)
    screen = window.screen() or QGuiApplication.primaryScreen()
    room = screen.availableGeometry() if screen is not None else None
    if room is not None:
        least_w, least_h = min(least_w, room.width()), min(least_h, room.height())
        usual_w = max(least_w, min(usual_w, room.width() - 40))
        usual_h = max(least_h, min(usual_h, room.height() - 60))
    window.setMinimumSize(QSize(least_w, least_h))
    if most is None:
        window.setMaximumSize(QSize(UNLIMITED, UNLIMITED))
    else:
        window.setMaximumSize(QSize(max(least_w, most[0]), max(least_h, most[1])))
    if window.testAttribute(Qt.WidgetAttribute.WA_WState_Created):
        desktop.allow_maximize(int(window.winId()), most is None)
    if not resize:
        return
    if window.isMaximized() or window.isFullScreen():
        window.showNormal()
    window.resize(usual_w, usual_h)
    if room is not None and window.isVisible():
        frame = window.frameGeometry()
        frame.moveCenter(room.center())
        window.move(max(room.left(), frame.left()), max(room.top(), frame.top()))


class WindowFit(QObject):
    """Keeps a window within its layout's sizes (see fit_window), also when the cards in it
    need more width after it was resized, rearranged, translated or given another skin."""

    def __init__(self, window: QWidget, kind: str, scroll: Callable[[], QScrollArea | None]):
        super().__init__(window)
        self.window = window
        self.kind = kind
        self.scroll = scroll
        self._later = QTimer(self)
        self._later.setSingleShot(True)
        self._later.setInterval(0)  # after the layouts have settled
        self._later.timeout.connect(lambda: self.apply(resize=False))
        window.installEventFilter(self)

    def apply(self, *, resize: bool) -> None:
        """Set the limits of the current layout; with `resize` also its usual size."""
        fit_window(self.window, self.kind, resize=resize, fits=self.scroll())
        if not resize:
            return
        self._later.start()  # the cards' width is known only once they are laid out

    def refit_later(self) -> None:
        """Check the limits again once the layouts have settled (the cards changed width)."""
        self._later.start()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self.window and event.type() in (QEvent.Type.Show, QEvent.Type.Resize):
            self._later.start()
        return super().eventFilter(watched, event)


class _PageContent(QWidget):
    """Tells its page whenever something inside changes size."""

    def __init__(self, on_layout_change: Callable[[], None]) -> None:
        super().__init__()
        self._on_layout_change = on_layout_change
        # A subclass of QWidget draws its style-sheet background only when asked to.
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

    def event(self, event: QEvent) -> bool:
        handled = super().event(event)
        if event.type() == QEvent.Type.LayoutRequest:
            self._on_layout_change()
        return handled


class Page(QScrollArea):
    """A scrollable page with a title; cards are added to `body`."""

    def __init__(self, title: str) -> None:
        super().__init__()
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._content = _PageContent(self._fit_height)
        self._content.setObjectName("page")
        self.body = QVBoxLayout(self._content)
        # Qt sizes wrapped labels as if they were narrow, so on its own the page would ask
        # for more height than it uses and show a scroll bar over empty space. The real
        # height for the current width is set in _fit_height instead.
        self.body.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
        self.body.setContentsMargins(28, 24, 28, 24)
        self.body.setSpacing(16)
        self.title_label = label(i18n.t(title), role="title")
        self.body.addWidget(self.title_label)
        self.setWidget(self._content)
        self.viewport().installEventFilter(self)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self.viewport() and event.type() == QEvent.Type.Resize:
            self._fit_height()
        return super().eventFilter(watched, event)

    def _fit_height(self) -> None:
        width = self.viewport().width()
        if self.body.hasHeightForWidth():
            needed = self.body.totalHeightForWidth(width)
        else:
            needed = self.body.totalMinimumSize().height()
        if self._content.minimumHeight() != needed:
            self._content.setMinimumHeight(needed)


class LanguageSwitch(QWidget):
    """EN / UA / RU buttons; `changed` carries the language code that was picked."""

    changed = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(2)
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._buttons: dict[str, QPushButton] = {}
        for code, title in i18n.LANGUAGES.items():
            choice = button(title, kind="lang")
            choice.setCheckable(True)
            choice.setChecked(code == i18n.language())
            choice.clicked.connect(lambda _checked=False, c=code: self._pick(c))
            self._group.addButton(choice)
            self._buttons[code] = choice
            row.addWidget(choice)
        row.addStretch(1)

    def button_for(self, code: str) -> QPushButton:
        return self._buttons[code]

    def _pick(self, code: str) -> None:
        if code != i18n.language():
            self.changed.emit(code)


class LookPicker(QWidget):
    """The skin, then dark, light or as in Windows and the accent color (for the standard skin).

    `changed` carries (mode, accent), `skin_changed` the skin's name and `layout_changed`
    the playback layout (player or classic).
    """

    changed = Signal(str, str)
    skin_changed = Signal(str)
    layout_changed = Signal(str)
    animation_changed = Signal(bool)

    def __init__(self) -> None:
        super().__init__()
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(10)

        column.addWidget(label(i18n.t("Playback view"), role="subtitle"))
        layouts = QHBoxLayout()
        layouts.setSpacing(2)
        self._layouts = QButtonGroup(self)
        self.layout_buttons: dict[str, QPushButton] = {}
        for name, title, tip in (
            ("player", i18n.t("Player"), i18n.t("Like a music app: the cover beside the track")),
            (
                "compact",
                i18n.t("Compact"),
                i18n.t("A big cover and the rest under it, in one column"),
            ),
            ("classic", i18n.t("Classic"), i18n.t("Everything in one compact card")),
        ):
            choice = button(title, kind="lang")
            choice.setCheckable(True)
            choice.setToolTip(tip)
            choice.clicked.connect(lambda _checked=False, n=name: self._pick_layout(n))
            self._layouts.addButton(choice)
            self.layout_buttons[name] = choice
            layouts.addWidget(choice)
        layouts.addStretch(1)
        column.addLayout(layouts)
        self.layout_buttons[theme.layout].setChecked(True)

        column.addWidget(label(i18n.t("Skin"), role="subtitle"))
        grid = QGridLayout()
        grid.setHorizontalSpacing(4)
        grid.setVerticalSpacing(4)
        self._skins = QButtonGroup(self)
        self.skin_buttons: dict[str, QPushButton] = {}
        for index, name in enumerate(theme.skins.SKINS):
            choice = button(i18n.t(SKIN_TITLES[name]), kind="lang")
            choice.setCheckable(True)
            choice.clicked.connect(lambda _checked=False, n=name: self._pick_skin(n))
            self._skins.addButton(choice)
            self.skin_buttons[name] = choice
            grid.addWidget(choice, index // 4, index % 4)
        column.addLayout(grid)

        skin = theme.current_skin()
        # Only a skin whose picture moves has the switch (Synthwave's sunset).
        self.animation = QCheckBox(i18n.t("Animate the background"))
        self.animation.setToolTip(
            i18n.t("Turn it off if the computer is slow: the picture then stays still.")
        )
        self.animation.setChecked(theme.animation)
        self.animation.toggled.connect(self.animation_changed)
        column.addWidget(self.animation)
        self.animation.setVisible(skin is not None and "sunset" in skin.decor)
        self.colors_note = label(
            i18n.t("Dark or light and the accent color go with the standard skin."), role="muted"
        )
        column.addWidget(self.colors_note)
        # Only after addWidget: shown without a parent, the label would open as a window of
        # its own, which takes the focus and closes the menu this picker sits in.
        self.colors_note.setVisible(skin is not None)

        modes = QHBoxLayout()
        modes.setSpacing(2)
        self._modes = QButtonGroup(self)
        self.mode_buttons: dict[str, QPushButton] = {}
        for mode, title in (
            ("dark", i18n.t("Dark")),
            ("light", i18n.t("Light")),
            ("system", i18n.t("As in Windows")),
        ):
            choice = button(title, kind="lang")
            choice.setCheckable(True)
            choice.setEnabled(skin is None)
            choice.clicked.connect(lambda _checked=False, m=mode: self._pick(m, None))
            self._modes.addButton(choice)
            self.mode_buttons[mode] = choice
            modes.addWidget(choice)
        modes.addStretch(1)
        column.addLayout(modes)

        accents = QHBoxLayout()
        accents.setSpacing(8)
        self._accents = QButtonGroup(self)
        self.accent_buttons: dict[str, QPushButton] = {}
        for name, color in theme.ACCENTS.items():
            swatch = QPushButton()
            swatch.setCheckable(True)
            swatch.setEnabled(skin is None)
            swatch.setFixedSize(28, 28)
            swatch.setCursor(Qt.CursorShape.PointingHandCursor)
            swatch.setToolTip(i18n.t(ACCENT_NAMES[name]))
            swatch.setAccessibleName(i18n.t(ACCENT_NAMES[name]))
            swatch.setStyleSheet(
                f"QPushButton {{ background: {color}; border-radius: 14px; "
                f"border: 3px solid {theme.BG_CARD}; padding: 0; }}"
                f"QPushButton:checked {{ border: 3px solid {theme.TEXT}; }}"
                f"QPushButton:disabled {{ background: {color}; border-color: {theme.BG_CARD}; }}"
            )
            swatch.clicked.connect(lambda _checked=False, n=name: self._pick(None, n))
            self._accents.addButton(swatch)
            self.accent_buttons[name] = swatch
            accents.addWidget(swatch)
        accents.addStretch(1)
        column.addLayout(accents)
        self.show_look(theme.mode, theme.accent_name)
        self.skin_buttons[theme.skin_name].setChecked(True)

    def show_look(self, mode: str, accent: str) -> None:
        self.mode_buttons[theme.clean_mode(mode)].setChecked(True)
        self.accent_buttons[theme.clean_accent(accent)].setChecked(True)

    def _pick(self, mode: str | None, accent: str | None) -> None:
        mode = mode or theme.mode
        accent = accent or theme.accent_name
        if (mode, accent) != (theme.mode, theme.accent_name):
            self.changed.emit(mode, accent)

    def _pick_skin(self, name: str) -> None:
        if name != theme.skin_name:
            self.skin_changed.emit(name)

    def _pick_layout(self, name: str) -> None:
        if name != theme.layout:
            self.layout_changed.emit(name)


# The skins' names as the picker shows them, in the order of theme.skins.SKINS.
SKIN_TITLES = {
    "standard": "Standard",
    "stage": "Stage",
    "air": "Air",
    "bento": "Bento",
    "hifi": "Hi-Fi deck",
    "synthwave": "Synthwave",
    "lofi": "Lo-fi",
    "vinyl": "Record",
    "cassette": "Cassette",
    "sketch": "Sketchbook",
}


def art_label(kind: str, width: int, height: int) -> QLabel | None:
    """The skin's picture (see theme.art) fitted into width x height, or None if it has none."""
    path = theme.art(kind)
    if path is None:
        return None
    image = QImage(str(path))
    if image.isNull():
        return None
    ratio = 2.0
    pixmap = QPixmap.fromImage(
        image.scaled(
            round(width * ratio),
            round(height * ratio),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
    )
    pixmap.setDevicePixelRatio(ratio)
    picture = QLabel()
    picture.setObjectName(f"{kind}Art")
    picture.setPixmap(pixmap)
    picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
    picture.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    return picture


# The accent colors' names as the picker shows them (theme.ACCENTS keeps the colors).
ACCENT_NAMES = {
    "violet": "Violet",
    "blue": "Blue",
    "teal": "Teal",
    "green": "Green",
    "orange": "Orange",
    "pink": "Pink",
}


def brand_plate(icon: QIcon) -> QWidget:
    """The program's icon and name, and in the player look the skin's line under the name;
    on a metal plate with screws in the skins that have one (the Hi-Fi deck)."""
    plate = theme.decor("plate")
    brand = Plate()
    brand.setObjectName("brandPlate" if plate else "brand")
    row = QHBoxLayout(brand)
    row.setContentsMargins(*((16, 10, 12, 10) if plate else (0, 0, 0, 0)))
    row.setSpacing(10)
    if not plate:
        logo = QLabel()
        if not icon.isNull():
            logo.setPixmap(icon.pixmap(34, 34))
        row.addWidget(logo)
    names = QVBoxLayout()
    names.setSpacing(0)
    name = QLabel(desktop.APP_NAME.upper() if theme.decor("upper") else desktop.APP_NAME)
    name.setObjectName("appName")
    names.addWidget(name)
    if theme.player_layout():
        skin = theme.current_skin()
        tagline = QLabel(
            skin.tagline if skin is not None and skin.tagline else i18n.t("bot for Discord")
        )
        tagline.setObjectName("tagline")
        names.addWidget(tagline)
    row.addLayout(names, stretch=1)
    head = art_label("head", 30, 30)
    if head is not None:
        row.addWidget(head)
    return brand
