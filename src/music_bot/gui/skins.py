"""Skins: whole looks for both windows, picked in Appearance next to dark/light and the accent.

"standard" is the usual look, with its dark or light mode and accent color. Every other skin
brings its own colors, extra style rules and, for some, pictures (assets/skins).
"""

from dataclasses import dataclass

STANDARD = "standard"


@dataclass(frozen=True)
class Skin:
    title: str  # English; shown through t()
    dark: bool
    accent: str
    colors: dict[str, str]  # replaces these names of the dark or light colors
    style: str = ""  # more style rules after the usual ones; may use the @color names
    side_art: str | None = None  # a picture in assets/skins for the sidebar of the main window
    head_art: str | None = None  # a small picture beside the name in the friends' window


_SCENE = Skin(
    "Stage",
    dark=True,
    accent="#8b7bff",
    colors={
        "sidebar": "#0e0f13",
        "main": "#13141a",
        "card": "#1b1d25",
        "input": "#101116",
        "button": "#262935",
        "buttonHover": "#30344a",
        "buttonPressed": "#1f2230",
        "buttonChecked": "#363a52",
        "border": "#262936",
        "text": "#eef0f6",
        "muted": "#9aa0b4",
        "navHover": "#181a22",
        "rowHover": "#232636",
    },
    style="""
QWidget#page {
    background: qradialgradient(cx:0.25, cy:0, radius:1.2, fx:0.25, fy:0,
        stop:0 #2b1e5e, stop:0.45 #16151f, stop:1 #13141a);
}
QFrame#card { border-radius: 14px; border: 1px solid #2a2d3c; }
QPushButton[kind="primary"] {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #8b7bff, stop:1 #ff5fa8);
}
QPushButton[kind="primary"]:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #9d8fff, stop:1 #ff78b6);
}
QPushButton[kind="nav"]:checked { background: #262938; border-left: 3px solid @accent; }
QLabel[role="trackTitle"] { font-size: 14pt; font-weight: 700; }
QLabel#cover { border-radius: 10px; }
""",
)

_DISCORD = Skin(
    "Like Discord",
    dark=True,
    accent="#5865f2",
    colors={
        "sidebar": "#2b2d31",
        "main": "#313338",
        "card": "#2b2d31",
        "input": "#1e1f22",
        "button": "#4e5058",
        "buttonHover": "#6d6f78",
        "buttonPressed": "#43444b",
        "buttonDisabled": "#3a3c42",
        "buttonChecked": "#404249",
        "border": "#3f4147",
        "text": "#dbdee1",
        "muted": "#b5bac1",
        "gray": "#80848e",
        "strong": "#f2f3f5",
        "navHover": "#35373c",
        "rowHover": "#393c41",
        "green": "#23a55a",
        "amber": "#f0b232",
        "red": "#f23f43",
        "scroll": "#1a1b1e",
        "scrollHover": "#202225",
    },
    style="""
QFrame#card { border: none; border-radius: 8px; }
QPushButton { border-radius: 4px; }
QLineEdit, QPlainTextEdit, QComboBox, QListWidget#queue { border: none; border-radius: 4px; }
QPushButton[kind="nav"] { border-radius: 4px; padding: 8px 10px; }
QPushButton[kind="nav"]:checked { background: #404249; }
QLabel#appName { font-weight: 800; }
""",
)

_AIR = Skin(
    "Air",
    dark=False,
    accent="#6c5cff",
    colors={
        "sidebar": "#ffffff",
        "main": "#f3f4f8",
        "card": "#ffffff",
        "input": "#f3f4f8",
        "button": "#eef0f5",
        "buttonHover": "#e4e7ef",
        "buttonPressed": "#d9dde8",
        "buttonChecked": "#e1def9",
        "border": "#e6e8ef",
        "text": "#1b1d26",
        "muted": "#6b7080",
        "navHover": "#f1f2f7",
        "rowHover": "#f0f1f6",
    },
    style="""
QWidget#sidebar { border-right: 1px solid #eceef3; }
QFrame#card { border-radius: 22px; border: 1px solid #eceef3; }
QPushButton { border-radius: 15px; padding: 8px 18px; }
QPushButton[kind="nav"] { border-radius: 18px; }
QPushButton[kind="nav"]:checked { background: #ece9ff; color: #4a3be0; }
QLineEdit, QComboBox { border-radius: 15px; padding: 7px 14px; }
QListWidget#queue { border-radius: 16px; background: #ffffff; }
QLabel[role="title"] { font-size: 19pt; font-weight: 700; }
QLabel#cover { border-radius: 16px; }
""",
)

_BENTO = Skin(
    "Bento",
    dark=True,
    accent="#c8f04a",
    colors={
        "sidebar": "#0f0f10",
        "main": "#0f0f10",
        "card": "#19191b",
        "input": "#111112",
        "button": "#242427",
        "buttonHover": "#2e2e32",
        "buttonPressed": "#1d1d20",
        "buttonChecked": "#2f3324",
        "border": "#2a2a2d",
        "text": "#f2f2f0",
        "muted": "#8e8e93",
        "navHover": "#18181a",
        "rowHover": "#202023",
        "onAccent": "#10120a",
    },
    style="""
QFrame#card { border-radius: 22px; border: 1px solid #222225; }
QPushButton { border-radius: 12px; }
QPushButton[kind="nav"] { border-radius: 12px; }
QPushButton[kind="nav"]:checked { background: #1c1f12; color: @accent; }
QLineEdit, QComboBox, QListWidget#queue { border-radius: 12px; }
QLabel[role="trackTitle"] { font-size: 14pt; font-weight: 800; }
QListWidget#queue, QPlainTextEdit { font-family: "Cascadia Mono", "Consolas", monospace; }
QLabel#cover { border-radius: 16px; }
""",
)

_HIFI = Skin(
    "Hi-Fi deck",
    dark=True,
    accent="#ffb43c",
    colors={
        "sidebar": "#3a2112",
        "main": "#1e1e20",
        "card": "#2a2a2d",
        "input": "#1a1006",
        "button": "#c9cdd3",
        "buttonHover": "#dadde2",
        "buttonPressed": "#aeb3ba",
        "buttonDisabled": "#4a4a4f",
        "buttonChecked": "#b9bec6",
        "border": "#3a3a3e",
        "text": "#ece6da",
        "muted": "#b0a48e",
        "gray": "#77705f",
        "strong": "#ffffff",
        "navHover": "rgba(0, 0, 0, 0.2)",
        "rowHover": "#3a2a12",
        "onAccent": "#2a1500",
        "green": "#4cff7a",
        "amber": "#ffb43c",
        "red": "#ff5a4c",
    },
    style="""
QWidget#sidebar {
    background-color: #3a2112; background-image: url("@skins/hifi-wood.png");
    border-right: 2px solid #120a05;
}
QWidget#sidebar QLabel { color: #f0e0c4; }
QFrame#card {
    border-radius: 8px; border: 1px solid #45454a;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #343437, stop:1 #222224);
}
QPushButton {
    color: #2a2a2c; font-weight: 700; border-radius: 5px; border: 1px solid #1a1a1a;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #e4e6e9, stop:0.5 #a9aeb5, stop:1 #e4e6e9);
}
QPushButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #f2f3f5, stop:0.5 #bdc1c7, stop:1 #f2f3f5);
}
QPushButton:pressed { background: #a9aeb5; }
QPushButton:disabled { color: #77705f; background: #3a3a3e; }
QPushButton[kind="primary"] {
    color: #2a1500; border: 1px solid #1a1a1a;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ffb04a, stop:1 #e0700f);
}
QPushButton[kind="primary"]:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ffc066, stop:1 #ec801f);
}
QPushButton[kind="nav"], QPushButton[kind="link"], QPushButton[kind="lang"],
QPushButton[kind="icon"] { background: transparent; border: none; font-weight: 600; }
QPushButton[kind="nav"] { color: #e8d8bd; }
QPushButton[kind="nav"]:hover { background: rgba(0, 0, 0, 0.2); color: #ffffff; }
QPushButton[kind="nav"]:checked {
    color: #2a2a2c; border: 1px solid #1a1a1a;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #e4e6e9, stop:0.5 #a9aeb5, stop:1 #e4e6e9);
}
QPushButton[kind="link"] { color: @muted; }
QPushButton[kind="lang"] { color: #d9c7a8; }
QPushButton[kind="lang"]:checked { background: rgba(0, 0, 0, 0.33); color: #ffb43c; }
QLineEdit, QPlainTextEdit, QListWidget#queue, QComboBox {
    background: #1a1006; color: #ffb43c; border: 2px solid #0b0b0c; border-radius: 6px;
    font-family: "Consolas", "Lucida Console", monospace; font-weight: 600;
}
QLabel[role="trackTitle"], QLabel[role="statusTitle"] {
    color: #ffb43c; font-family: "Consolas", "Lucida Console", monospace; font-weight: 700;
}
QLabel#cover { border: 4px solid #0d0d0e; border-radius: 4px; }
QSlider::groove:horizontal { height: 8px; background: #3a2a12; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #ffb43c; border-radius: 2px; }
QSlider::handle:horizontal {
    width: 14px; height: 18px; margin: -6px 0; border-radius: 3px; border: 1px solid #1a1a1a;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #e4e6e9, stop:1 #8d9299);
}
""",
    side_art="hifi-side.png",
)

_SYNTH = Skin(
    "Synthwave",
    dark=True,
    accent="#ff2a6d",
    colors={
        "sidebar": "#0a011a",
        "main": "#0d0221",
        "card": "#12042a",
        "input": "#07010f",
        "button": "#0d0221",
        "buttonHover": "#1b0840",
        "buttonPressed": "#07010f",
        "buttonDisabled": "#150a2a",
        "buttonChecked": "#24104d",
        "border": "#3b1d6e",
        "text": "#f4ecff",
        "muted": "#b9a6dd",
        "gray": "#7d6aa6",
        "strong": "#ffffff",
        "navHover": "#170733",
        "rowHover": "#24104d",
        "green": "#05d9e8",
        "amber": "#ffd166",
        "red": "#ff2a6d",
        "scroll": "#3b1d6e",
        "scrollHover": "#5a2fa0",
        "inputDisabled": "#0a0418",
        "inputDisabledBorder": "#2a1450",
    },
    style="""
QWidget#page, QWidget#root {
    background-color: @main; background-image: url("@skins/synthwave-tile.png");
}
QWidget#sidebar { border-right: 1px solid #05d9e8; }
QFrame#card { border: 1px solid #b537f2; border-radius: 6px; }
QPushButton {
    color: #05d9e8; border: 1px solid #05d9e8; border-radius: 14px; font-weight: 700;
}
QPushButton:hover { background: rgba(5, 217, 232, 0.13); }
QPushButton[kind="primary"] {
    color: #ffffff; border: none;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #ff2a6d, stop:1 #b537f2);
}
QPushButton[kind="primary"]:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #ff4d86, stop:1 #c55cf5);
}
QPushButton[kind="nav"], QPushButton[kind="link"], QPushButton[kind="lang"],
QPushButton[kind="icon"] { border: none; }
QPushButton[kind="nav"] { color: #b9a6dd; border-radius: 4px; }
QPushButton[kind="nav"]:checked {
    color: #ffffff; border-left: 3px solid #ff2a6d;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(255, 42, 109, 0.33), stop:1 rgba(181, 55, 242, 0.06));
}
QPushButton[kind="lang"]:checked { background: transparent; color: #ff2a6d; }
QLineEdit, QComboBox { border: none; border-bottom: 2px solid #05d9e8; border-radius: 0; }
QLabel#appName, QLabel[role="title"], QLabel[role="statusTitle"], QLabel[role="trackTitle"] {
    font-style: italic; font-weight: 900; color: #ff7ad9;
}
QLabel[role="cardTitle"] { font-style: italic; font-weight: 800; color: #05d9e8; }
QLabel[role="trackTitle"] { font-size: 15pt; }
QSlider::groove:horizontal { height: 4px; background: #2a1450; }
QSlider::sub-page:horizontal {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #05d9e8, stop:1 #ff2a6d);
}
QSlider::handle:horizontal {
    background: #ffffff; border: 3px solid #ff2a6d; width: 10px; height: 10px;
    margin: -6px 0; border-radius: 8px;
}
QLabel#cover { border: 1px solid #05d9e8; border-radius: 4px; }
""",
    side_art="synthwave-side.png",
    head_art="synthwave-head.png",
)

# The skins in the order the picker lists them; None is the usual look.
SKINS: dict[str, Skin | None] = {
    STANDARD: None,
    "stage": _SCENE,
    "discord": _DISCORD,
    "air": _AIR,
    "bento": _BENTO,
    "hifi": _HIFI,
    "synthwave": _SYNTH,
}
TITLES: dict[str, str] = {
    name: (skin.title if skin is not None else "Standard") for name, skin in SKINS.items()
}


def clean(value: str | None) -> str:
    value = (value or "").strip().lower()
    return value if value in SKINS else STANDARD
