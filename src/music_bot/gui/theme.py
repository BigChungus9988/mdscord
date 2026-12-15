"""Colors and the Qt style sheet of the control window: a dark or light look and an accent.

The color names below are read whenever something is drawn, so `use` changes them for
everything drawn afterwards; the window then builds its pages again (as for a language switch).
"""

from pathlib import Path
from typing import Literal

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication, QPalette
from PySide6.QtWidgets import QApplication

from . import skins

# The pictures the style sheet and the window use.
ASSETS = Path(__file__).resolve().parent.parent / "assets"

Mode = Literal["dark", "light", "system"]
MODES: tuple[Mode, ...] = ("dark", "light", "system")
DEFAULT_MODE: Mode = "dark"

# The accent colors to choose from; the first one is the default.
ACCENTS: dict[str, str] = {
    "violet": "#7c6cff",
    "blue": "#3b82f6",
    "teal": "#14b8a6",
    "green": "#22a861",
    "orange": "#f07c1e",
    "pink": "#e8488f",
}
DEFAULT_ACCENT = "violet"

_DARK = {
    "sidebar": "#15161a",
    "main": "#1c1d22",
    "card": "#25272e",
    "input": "#17181c",
    "button": "#33363f",
    "buttonHover": "#3e424c",
    "buttonPressed": "#2b2e36",
    "buttonDisabled": "#2a2c33",
    "buttonChecked": "#474b57",
    "border": "#34373f",
    "text": "#e9eaee",
    "muted": "#9da1ac",
    "gray": "#6d7280",
    "strong": "#ffffff",
    "handle": "#ffffff",
    "navHover": "#1e2026",
    "inputDisabled": "#202127",
    "inputDisabledBorder": "#2c2e35",
    "rowHover": "#262833",
    "checkBorder": "#555a67",
    "scroll": "#3d414b",
    "scrollHover": "#4b505c",
    "green": "#3ecf8e",
    "amber": "#f5b83d",
    "red": "#f2646a",
}
_LIGHT = {
    "sidebar": "#eceef2",
    "main": "#f6f7f9",
    "card": "#ffffff",
    "input": "#f2f3f6",
    "button": "#e4e6eb",
    "buttonHover": "#d9dce3",
    "buttonPressed": "#cdd1da",
    "buttonDisabled": "#eceef1",
    "buttonChecked": "#d3d7e0",
    "border": "#dcdfe5",
    "text": "#1d2026",
    "muted": "#5f6573",
    "gray": "#9aa0ad",
    "strong": "#11131a",
    "handle": "#ffffff",
    "navHover": "#e2e5eb",
    "inputDisabled": "#eef0f3",
    "inputDisabledBorder": "#e2e5ea",
    "rowHover": "#e8eaf0",
    "checkBorder": "#b8bdc8",
    "scroll": "#c9cdd6",
    "scrollHover": "#b3b8c3",
    "green": "#1f9d63",
    "amber": "#b7791f",
    "red": "#d63f48",
}

DEFAULT_SKIN = skins.STANDARD

# What is in use now; `use` changes these.
mode: Mode = DEFAULT_MODE
accent_name = DEFAULT_ACCENT
skin_name = DEFAULT_SKIN
dark = True
BG_SIDEBAR = _DARK["sidebar"]
BG_MAIN = _DARK["main"]
BG_CARD = _DARK["card"]
BG_INPUT = _DARK["input"]
BG_BUTTON = _DARK["button"]
BORDER = _DARK["border"]
TEXT = _DARK["text"]
MUTED = _DARK["muted"]
ACCENT = ACCENTS[DEFAULT_ACCENT]
GREEN = _DARK["green"]
AMBER = _DARK["amber"]
RED = _DARK["red"]
GRAY = _DARK["gray"]
_tokens: dict[str, str] = {}
_applied: tuple[object, str] | None = None  # the application and the style sheet it got last


def clean_mode(value: str | None) -> Mode:
    value = (value or "").strip().lower()
    return value if value in MODES else DEFAULT_MODE  # type: ignore[return-value]


clean_skin = skins.clean


# How the playback part of both windows is laid out (see Settings.layout).
LAYOUTS = ("player", "compact", "classic")
DEFAULT_LAYOUT = "player"
layout = DEFAULT_LAYOUT


def clean_layout(value: str | None) -> str:
    value = (value or "").strip().lower()
    return value if value in LAYOUTS else DEFAULT_LAYOUT


def set_layout(value: str | None) -> None:
    """Use this layout for the windows built from now on."""
    global layout
    layout = clean_layout(value)


# Whether the skins' pictures move (the Synthwave sunset); see Settings.animation.
animation = True


def set_animation(on: bool) -> None:
    """Let the skins' pictures move, or keep them still, in the windows built from now on."""
    global animation
    animation = bool(on)


def player_layout() -> bool:
    """The look of a music app: wide (player) or in one column (compact)."""
    return layout in ("player", "compact")


def wide_layout() -> bool:
    """The cover beside the track and the cards in two columns, when the window has room."""
    return layout == "player"


# Window sizes for each layout, as (width, height): the smallest the layout still fits in,
# the size it opens at (and gets when the layout is picked) and the largest it still fills.
# The main window has the menu on the left; the client window has the cards alone.
# The smallest, usual and largest size of each window in each layout. The player has no
# largest size: it fills the screen when maximized (Windows greys out the Maximize button of
# a window that has a largest size). The narrow layouts stay narrow.
Size = tuple[int, int]
WINDOW_SIZES: dict[str, dict[str, tuple[Size, Size, Size | None]]] = {
    "client": {
        "player": ((1000, 680), (1200, 860), None),
        "compact": ((500, 700), (580, 900), (760, 1320)),
        "classic": ((480, 600), (560, 860), (760, 1320)),
    },
    "main": {
        "player": ((1240, 720), (1440, 900), None),
        "compact": ((900, 640), (1040, 880), (1240, 1320)),
        "classic": ((880, 600), (1040, 860), (1240, 1320)),
    },
}


def window_sizes(kind: str, for_layout: str | None = None) -> tuple[Size, Size, Size | None]:
    """The smallest, usual and largest size (None: no limit) of a window ("client" or "main")
    in a layout."""
    return WINDOW_SIZES[kind][clean_layout(for_layout or layout)]


def current_skin() -> skins.Skin | None:
    """The skin in use, or None for the usual look."""
    return skins.SKINS[skin_name]


def decor(name: str) -> bool:
    """Whether the skin in use draws `name` (see skins.DECOR) in the player look."""
    skin = current_skin()
    return player_layout() and skin is not None and name in skin.decor


def color(name: str, default: str | None = None) -> str:
    """A color of the look in use by its name ("muted", "accent", ...)."""
    return _tokens.get(f"@{name}") or (default if default is not None else TEXT)


def clean_accent(value: str | None) -> str:
    value = (value or "").strip().lower()
    return value if value in ACCENTS else DEFAULT_ACCENT


def system_is_dark() -> bool:
    """Whether Windows uses dark mode for apps; dark when it can't be told."""
    hints = QGuiApplication.styleHints() if QGuiApplication.instance() is not None else None
    if hints is None:
        return True
    return hints.colorScheme() != Qt.ColorScheme.Light


def _mix(one: str, other: str, share: float) -> str:
    """`share` of `one` and the rest of `other`."""
    a, b = QColor(one), QColor(other)
    return QColor(
        round(a.red() * share + b.red() * (1 - share)),
        round(a.green() * share + b.green() * (1 - share)),
        round(a.blue() * share + b.blue() * (1 - share)),
    ).name()


def use(
    new_mode: str | None = DEFAULT_MODE,
    accent: str | None = DEFAULT_ACCENT,
    new_skin: str | None = DEFAULT_SKIN,
) -> None:
    """Switch the colors; `system` follows the dark or light mode of Windows.

    A skin other than the standard one brings its own colors and accent; the mode and the
    accent are still kept, for when the standard look comes back.
    """
    global mode, accent_name, skin_name, dark, BG_SIDEBAR, BG_MAIN, BG_CARD, BG_INPUT
    global BG_BUTTON, BORDER, TEXT, MUTED, ACCENT, GREEN, AMBER, RED, GRAY, _tokens
    mode, accent_name, skin_name = clean_mode(new_mode), clean_accent(accent), clean_skin(new_skin)
    skin = current_skin()
    if skin is None:
        dark = system_is_dark() if mode == "system" else mode == "dark"
        colors = dict(_DARK if dark else _LIGHT)
        base = ACCENTS[accent_name]
    else:
        dark = skin.dark
        colors = dict(_DARK if dark else _LIGHT) | skin.colors
        base = skin.accent
    colors |= {
        "accent": base,
        "accentHover": QColor(base).lighter(112).name(),
        "accentPressed": QColor(base).darker(112).name(),
        "accentDisabled": _mix(base, colors["main"], 0.3),
        "accentDisabledText": _mix(colors["text"], colors["main"], 0.5),
        "onAccent": "#ffffff",
    }
    if skin is not None and "onAccent" in skin.colors:
        colors["onAccent"] = skin.colors["onAccent"]
    BG_SIDEBAR, BG_MAIN, BG_CARD = colors["sidebar"], colors["main"], colors["card"]
    BG_INPUT, BG_BUTTON, BORDER = colors["input"], colors["button"], colors["border"]
    TEXT, MUTED, GRAY, ACCENT = colors["text"], colors["muted"], colors["gray"], base
    GREEN, AMBER, RED = colors["green"], colors["amber"], colors["red"]
    _tokens = {f"@{name}": value for name, value in colors.items()}


_STYLE = """
QWidget#root, QWidget#page { background: @main; }
QWidget#sidebar { background: @sidebar; }
QDialog#setup { background: @main; }
QScrollArea { background: @main; border: none; }
QLabel { color: @text; background: transparent; }
QLabel#appName { font-size: 13pt; font-weight: 600; }
QLabel[role="title"] { font-size: 17pt; font-weight: 600; }
QLabel[role="cardTitle"] { font-size: 11pt; font-weight: 600; }
QLabel[role="subtitle"] { font-weight: 600; }
QLabel[role="statusTitle"] { font-size: 15pt; font-weight: 600; }
QLabel[role="muted"] { color: @muted; }
QLabel[role="muted"]:disabled { color: @gray; }
QLabel[role="trackTitle"] { font-size: 12pt; font-weight: 600; }
QLabel#cover { background: @input; border-radius: 6px; color: @muted; font-size: 20pt; }
QLabel[role="step"] { color: @text; }
QLabel[state="ok"] { color: @green; }
QLabel[state="error"] { color: @red; }
QLabel[state="warn"] { color: @amber; }
QLabel[state="busy"] { color: @muted; }

QFrame#card { background: @card; border: 1px solid @border; border-radius: 10px; }

QFrame#player { background: transparent; border: none; }
QLabel#bigCover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 @accent, stop:1 @card);
    border-radius: 18px; color: @onAccent; font-size: 64pt;
}
QLabel#smallCover { background: @button; border-radius: 6px; color: @muted; font-size: 12pt; }
QLabel[role="playerTitle"] { font-size: 18pt; font-weight: 700; }
QLabel[role="playerTitle"][hero="true"] { font-size: 30pt; font-weight: 800; }
QLabel[role="eyebrow"] { color: @accent; font-size: 9pt; font-weight: 700; }
QLabel[role="chip"] {
    background: @button; color: @text; border-radius: 12px; padding: 3px 12px; font-size: 9pt;
}
QLabel[role="time"] { color: @muted; font-size: 9pt; }
QLabel[role="footerName"] { color: @text; font-weight: 600; }
QPushButton[toggle="true"] { padding: 8px 18px; font-size: 11pt; font-weight: 600; }
QPushButton[kind="transport"] {
    background: transparent; color: @text; border: none; border-radius: 24px; padding: 0;
    font-size: 18pt;
}
QPushButton[kind="transport"]:hover { background: @buttonHover; }
QPushButton[kind="transport"]:disabled { background: transparent; color: @gray; }
QPushButton[kind="play"] {
    background: @text; color: @main; border: none; border-radius: 34px; padding: 0;
    font-size: 22pt;
}
QPushButton[kind="play"]:hover { background: @muted; }
QPushButton[kind="play"]:disabled { background: @button; color: @gray; }
QLabel[role="queueNumber"] { color: @muted; font-size: 10pt; }
QComboBox#channelPick { min-width: 84px; }
QLabel[role="queueTime"] { color: @muted; }
QLabel[role="queueTitle"] { color: @text; font-weight: 600; }
QLabel[role="lcdLine"] { color: @muted; }
QLabel[role="deckCaption"] { color: @muted; font-size: 8pt; font-weight: 700; }
QLineEdit#searchField { padding: 9px 12px; border-radius: 10px; }
QPushButton[kind="tab"] {
    background: transparent; color: @muted; padding: 6px 14px; border-radius: 8px;
    font-weight: 600;
}
QPushButton[kind="tab"]:hover { color: @text; }
QPushButton[kind="tab"]:checked { background: @button; color: @strong; }
QPushButton[kind="round"] {
    background: @button; border-radius: 15px; padding: 0; min-width: 30px; min-height: 30px;
}
QPushButton[kind="round"]:hover { background: @buttonHover; }
QPushButton[kind="setup"] {
    background: transparent; color: @muted; text-align: left; padding: 8px 14px;
}
QPushButton[kind="setup"]:hover { color: @text; }
QLabel#tagline { color: @muted; font-size: 9pt; }
QLabel[role="sideSection"] {
    color: @gray; font-size: 8pt; font-weight: 700; padding: 14px 14px 4px 14px;
}
QLabel[role="navCount"] { color: @gray; font-size: 9pt; }
QFrame#hostCard {
    background: @card; border: 1px solid @border; border-radius: 10px;
}
QLabel[role="hostTitle"] { color: @strong; font-weight: 600; }
QLabel[role="hostName"] { color: @strong; font-weight: 700; }
QLabel[role="hostCaption"] { color: @muted; font-size: 8pt; font-weight: 700; }
QLabel[role="hostLine"] { color: @muted; }
QLabel[role="hostNote"] { color: @gray; font-size: 9pt; }
QLabel#hostLcd {
    background: #07150a; color: @gray; border: 2px solid #050505; border-radius: 6px;
    padding: 6px 12px; font-family: "Consolas", "Lucida Console", monospace;
    font-size: 15pt; font-weight: 700;
}
QLabel#hostLcd[online="true"] { color: @green; }
QFrame#statusBar { background: @card; border: 1px solid @border; border-radius: 20px; }
QLabel[role="statusTag"] { color: @gray; font-weight: 800; }
QLabel[role="statusTag"][on="true"] { color: @green; }
QLabel[role="statusDetail"] { color: @text; }
QPushButton#botToggle[stop="true"] { color: @red; }
QListWidget#playerQueue { background: transparent; border: none; padding: 0; outline: none; }
QListWidget#playerQueue::item { border-radius: 6px; }
QListWidget#playerQueue::item:selected, QListWidget#playerQueue::item:hover {
    background: @rowHover;
}

QPushButton {
    background: @button; color: @text; border: none; border-radius: 6px; padding: 8px 16px;
}
QPushButton:hover { background: @buttonHover; }
QPushButton:pressed { background: @buttonPressed; }
QPushButton:disabled { background: @buttonDisabled; color: @gray; }
QPushButton:checked { background: @buttonChecked; }
QPushButton[kind="primary"] { background: @accent; color: @onAccent; font-weight: 600; }
QPushButton[kind="primary"]:hover { background: @accentHover; }
QPushButton[kind="primary"]:pressed { background: @accentPressed; }
QPushButton[kind="primary"]:disabled { background: @accentDisabled; color: @accentDisabledText; }
QPushButton[kind="big"] { padding: 12px 22px; font-size: 11pt; }
QPushButton[kind="link"] { background: transparent; color: @muted; padding: 4px 6px; }
QPushButton[kind="link"]:hover { color: @text; }
QPushButton[kind="lang"] { background: transparent; color: @muted; padding: 3px 7px; }
QPushButton[kind="lang"]:hover { color: @text; }
QPushButton[kind="lang"]:checked { background: @card; color: @strong; font-weight: 600; }
QPushButton[kind="nav"] {
    background: transparent; color: @muted; text-align: left; padding: 10px 14px;
    border-radius: 8px; font-size: 10.5pt;
}
QPushButton[kind="nav"]:hover { background: @navHover; color: @text; }
QPushButton[kind="nav"]:checked { background: @card; color: @strong; font-weight: 600; }

QLineEdit, QPlainTextEdit {
    background: @input; color: @text; border: 1px solid @border; border-radius: 6px;
    padding: 7px 9px; selection-background-color: @accent; selection-color: @onAccent;
}
QLineEdit:focus { border-color: @accent; }
QLineEdit:disabled { color: @gray; background: @inputDisabled; border-color: @inputDisabledBorder; }
QPlainTextEdit { padding: 8px; }
QComboBox {
    background: @input; color: @text; border: 1px solid @border; border-radius: 6px;
    padding: 6px 9px;
}
QComboBox:focus { border-color: @accent; }
QComboBox QAbstractItemView {
    background: @card; color: @text; border: 1px solid @border; outline: none;
    selection-background-color: @accent; selection-color: @onAccent;
}

QPushButton[kind="icon"] { background: transparent; color: @muted; padding: 2px 8px; }
QPushButton[kind="icon"]:hover { color: @red; }

QSlider::groove:horizontal { height: 4px; background: @button; border-radius: 2px; }
QSlider::sub-page:horizontal { background: @accent; border-radius: 2px; }
QSlider::handle:horizontal {
    background: @handle; width: 12px; height: 12px; margin: -4px 0; border-radius: 6px;
}
QSlider::sub-page:horizontal:disabled { background: @gray; }
QSlider::handle:horizontal:disabled { background: @gray; }

QListWidget#queue {
    background: @input; color: @text; border: 1px solid @border; border-radius: 6px;
    padding: 4px; outline: none;
}
QListWidget#queue::item { border-radius: 4px; }
QListWidget#queue::item:selected, QListWidget#queue::item:hover { background: @rowHover; }

QCheckBox { color: @text; spacing: 10px; }
QCheckBox::indicator {
    width: 18px; height: 18px; border: 1px solid @checkBorder; border-radius: 5px;
    background: @input;
}
QCheckBox::indicator:hover { border-color: @accent; }
QCheckBox::indicator:checked {
    background: @accent; border-color: @accent; image: url("@check");
}

QScrollBar:vertical { background: transparent; width: 12px; margin: 2px; }
QScrollBar::handle:vertical { background: @scroll; border-radius: 4px; min-height: 32px; }
QScrollBar::handle:vertical:hover { background: @scrollHover; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }

QMenu { background: @card; color: @text; border: 1px solid @border; padding: 6px; }
QMenu::item { padding: 6px 22px; border-radius: 4px; }
QMenu::item:selected { background: @accent; color: @onAccent; }
QMenu::separator { height: 1px; background: @border; margin: 5px 8px; }
QToolTip { background: @card; color: @text; border: 1px solid @border; padding: 4px; }
"""


def style_sheet(assets: Path) -> str:
    """The style sheet for the colors in use; `assets` is the folder with its images."""
    tokens = {
        **_tokens,
        "@check": (assets / "check.png").as_posix(),
        "@skins": (assets / "skins").as_posix(),
    }
    skin = current_skin()
    sheet = _STYLE + (skin.style if skin is not None else "")
    # Longer names first, so that a short token never cuts into a longer one.
    for token in sorted(tokens, key=len, reverse=True):
        sheet = sheet.replace(token, tokens[token])
    return sheet


def art(kind: str) -> Path | None:
    """The skin's picture for the sidebar ("side"), by the name ("head") or behind the track
    ("hero" and, in front of it, "hero_front")."""
    skin = current_skin()
    if skin is None:
        return None
    name = {
        "side": skin.side_art,
        "head": skin.head_art,
        "hero": skin.hero_art,
        "hero_front": skin.hero_front_art,
    }.get(kind)
    if name is None:
        return None
    path = ASSETS / "skins" / name
    return path if path.is_file() else None


def palette() -> QPalette:
    """A palette for everything the style sheet does not cover (dialogs, check boxes)."""
    colors = QPalette()
    roles = QPalette.ColorRole
    for role, color in (
        (roles.Window, BG_MAIN),
        (roles.WindowText, TEXT),
        (roles.Base, BG_INPUT),
        (roles.AlternateBase, BG_CARD),
        (roles.Text, TEXT),
        (roles.Button, BG_BUTTON),
        (roles.ButtonText, TEXT),
        (roles.ToolTipBase, BG_CARD),
        (roles.ToolTipText, TEXT),
        (roles.PlaceholderText, GRAY),
        (roles.Highlight, ACCENT),
        (roles.HighlightedText, _tokens["@onAccent"]),
        (roles.Link, ACCENT),
    ):
        colors.setColor(role, QColor(color))
    disabled = QPalette.ColorGroup.Disabled
    for role in (roles.WindowText, roles.Text, roles.ButtonText):
        colors.setColor(disabled, role, QColor(GRAY))
    return colors


def apply(
    assets: Path = ASSETS,
    new_mode: str | None = None,
    accent: str | None = None,
    skin: str | None = None,
) -> None:
    """Switch the colors (None keeps what is in use) and restyle the whole application."""
    global _applied
    use(
        mode if new_mode is None else new_mode,
        accent_name if accent is None else accent,
        skin_name if skin is None else skin,
    )
    app = QApplication.instance()
    if not isinstance(app, QApplication):
        return
    sheet = style_sheet(assets)
    if _applied == (app, sheet):
        return  # restyling every widget again is slow and changes nothing
    app.setPalette(palette())
    app.setStyleSheet(sheet)
    _applied = (app, sheet)


use()
