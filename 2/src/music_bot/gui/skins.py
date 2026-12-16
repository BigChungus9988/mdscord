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
    # Behind the track in the player look, at the panel's right edge (with the "sunset" decor):
    # the sky and the sun, and the mountains and the floor in front of them. The window draws
    # the stars, the sun's stripes and the floor's lines between the two (see decor.Sunset).
    hero_art: str | None = None
    hero_front_art: str | None = None
    # Under the program's name in the sidebar; "" means the usual "bot for Discord".
    tagline: str = ""
    # Before the status in the bar, while the bot runs and while it doesn't ("ON AIR").
    status_tags: tuple[str, str] | None = None
    # What the player look draws in this skin's style (see DECOR).
    decor: frozenset[str] = frozenset()
    # A painted look for the client window (see gui/looks): drawn as its mockup, with its own
    # fonts and art. The colors above still serve the dialogs, menus and the main window.
    look: str | None = None


# The extras a skin's player look can ask for:
DECOR = {
    "upper": "menu, card titles and the track in capitals",
    "plate": "the program's name on a metal plate",
    "led": "a lamp on each menu button",
    "screws": "screws in the corners of each card",
    "lcd": "the track, the queue and the field on an amber display",
    "glow": "glowing display text",
    "vu": "two VU meters beside the track (they follow the music's rhythm, not its sound)",
    "segments": "the progress bar made of lit segments",
    "knob": "a volume knob instead of a slider",
    "bars": "the volume as rising bars",
    "remaining": "the time left instead of the length",
    "no_chip": "the voice channel in the line under the title, not in a chip above it",
    "keys": "square transport keys instead of a round play button",
    "sunset": "a sunset behind the track (the skin's hero_art and hero_front_art)",
    "zero": "queue numbers in two digits (01, 02, ...)",
    "mark": "a ▶ before Now playing",
}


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
    background: qlineargradient(x1:0.1, y1:0, x2:0.25, y2:1,
        stop:0 #3a1262, stop:0.22 #1d1530, stop:0.45 #13141a, stop:1 #13141a);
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
QLabel#bigCover {
    border-radius: 22px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #d21cff, stop:0.6 #8a1cf0, stop:1 #1b1d25);
}
QLabel[role="playerTitle"] { font-size: 24pt; font-weight: 800; }
QLabel[role="eyebrow"] { color: #c9c4e6; }
QLabel[role="chip"] { background: #262935; color: #eef0f6; border-radius: 10px; }
""",
)

_AIR = Skin(
    "Air",
    dark=False,
    accent="#fa2d55",
    colors={
        "sidebar": "#ffffff",
        "main": "#f3f4f8",
        "card": "#ffffff",
        "input": "#f3f4f8",
        "button": "#eef0f5",
        "buttonHover": "#e4e7ef",
        "buttonPressed": "#d9dde8",
        "buttonChecked": "#ffe3e9",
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
QPushButton[kind="nav"]:checked { background: #ffeef1; color: #e0193f; }
QLineEdit, QComboBox { border-radius: 15px; padding: 7px 14px; }
QListWidget#queue { border-radius: 16px; background: #ffffff; }
QLabel[role="title"] { font-size: 19pt; font-weight: 700; }
QLabel#cover { border-radius: 16px; }
QLabel#bigCover {
    border-radius: 32px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #ffb3c2, stop:1 #ffe3ea);
}
QLabel#smallCover { border-radius: 12px; }
QPushButton[kind="play"] { background: @accent; color: #ffffff; }
QPushButton[kind="play"]:hover { background: @accentHover; }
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
        "segmentLow": "#c8f04a",
        "segmentHigh": "#e4ff8a",
        "segmentOff": "#2e2e32",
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
QLabel#bigCover {
    border-radius: 24px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #c8f04a, stop:1 #1c1f12);
    color: #0b0b0c;
}
QLabel#smallCover { border-radius: 10px; }
QLabel[role="playerTitle"] { font-weight: 800; }
QLabel[role="time"] { font-family: "Cascadia Mono", "Consolas", monospace; }
QPushButton[kind="play"] { background: @accent; color: #0b0b0c; }
QPushButton[kind="play"]:hover { background: @accentHover; }
QLabel[role="cardTitle"] { font-size: 9pt; font-weight: 700; color: #8e8e93; }
QLabel[role="queueNumber"], QLabel[role="queueTime"] {
    font-family: "Cascadia Mono", "Consolas", monospace;
}
QLabel[role="eyebrow"] { color: #8e8e93; }
""",
    decor=frozenset({"zero", "bars"}),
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
        "navIcon": "#e8d8bd",
        "navIconOn": "#2a2a2c",
        "checkIcon": "#2a2a2c",
        "stopIcon": "#ffffff",
        "roundIcon": "#2a2a2c",
        "saveIcon": "#ffb43c",
        "segmentLow": "#ffb43c",
        "segmentHigh": "#ff8a1c",
        "segmentOff": "#3d2a10",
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
QLabel[role="trackTitle"], QLabel[role="statusTitle"], QLabel[role="playerTitle"],
QLabel[role="time"] {
    color: #ffb43c; font-family: "Consolas", "Lucida Console", monospace; font-weight: 700;
}
QLabel#cover, QLabel#bigCover, QLabel#smallCover { border: 4px solid #0d0d0e; border-radius: 4px; }
QLabel#bigCover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #5a3a1a, stop:1 #1a1006);
    color: #ffb43c;
}
QPushButton[kind="transport"] { color: #ffb43c; }
QPushButton[kind="play"] {
    color: #2a1500; border: 2px solid #1a1a1a;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ffb04a, stop:1 #e0700f);
}
QPushButton[kind="play"]:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ffc066, stop:1 #ec801f);
}
QPushButton[kind="play"]:disabled { background: #3a3a3e; color: #77705f; }
QSlider::groove:horizontal { height: 8px; background: #3a2a12; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #ffb43c; border-radius: 2px; }
QSlider::handle:horizontal {
    width: 14px; height: 18px; margin: -6px 0; border-radius: 3px; border: 1px solid #1a1a1a;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #e4e6e9, stop:1 #8d9299);
}
QFrame#brandPlate, QFrame#hostCard {
    border: 1px solid #111; border-radius: 6px;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #eef0f2, stop:0.5 #b6bbc2, stop:1 #e2e4e8);
}
QFrame#brandPlate QLabel#appName { color: #1f1f21; font-size: 15pt; font-weight: 900; }
QFrame#brandPlate QLabel#tagline { color: #3a3a3c; font-size: 7pt; font-weight: 800; }
QFrame#hostCard QLabel[role="hostCaption"] { color: #4a4a4d; }
QFrame#hostCard QLabel[role="hostName"] { color: #1f1f21; font-size: 10.5pt; font-weight: 800; }
QWidget#sidebar QLabel[role="sideSection"] { color: #e8c99a; }
QWidget#sidebar QPushButton[kind="nav"] {
    color: #f0e0c4; padding: 12px 16px; border-radius: 6px; font-size: 10.5pt; font-weight: 800;
    border: 1px solid rgba(0, 0, 0, 0.45); background: rgba(0, 0, 0, 0.22);
}
QWidget#sidebar QPushButton[kind="nav"]:hover { background: rgba(0, 0, 0, 0.35); color: #ffffff; }
QWidget#sidebar QPushButton[kind="nav"]:checked {
    color: #232325; border: 1px solid #111;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #eef0f2, stop:0.5 #b6bbc2, stop:1 #e2e4e8);
}
QWidget#sidebar QPushButton[kind="setup"] { color: #f0e0c4; background: transparent; border: none; }
QWidget#sidebar QPushButton[kind="lang"] {
    color: #d9c7a8; border: 1px solid rgba(0, 0, 0, 0.45); background: rgba(0, 0, 0, 0.22);
    padding: 4px 10px; border-radius: 4px;
}
QWidget#sidebar QPushButton[kind="lang"]:checked { color: #ffb43c; background: rgba(0, 0, 0, 0.45); }
QFrame#statusBar { background: #111112; border: 2px solid #0b0b0c; border-radius: 8px; }
QFrame#statusBar QLabel[role="statusTitle"] {
    color: #ece6da; font-family: "Segoe UI", sans-serif; font-size: 11pt; font-weight: 600;
}
QLabel[role="statusTag"] { font-size: 13pt; font-weight: 900; }
QPushButton#botToggle[stop="true"] {
    color: #ffffff; border: 1px solid #1a1a1a;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ef5a4a, stop:1 #b82618);
}
QPushButton#botToggle[stop="true"]:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ff6b5b, stop:1 #c93524);
}
QFrame#hero {
    border-radius: 8px; border: 1px solid #45454a;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #343437, stop:1 #222224);
}
QFrame#lcd, QLabel[role="lcdValue"] {
    border: 3px solid #0b0b0c; border-radius: 8px;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2c1c07, stop:1 #150d03);
}
QLabel[role="lcdLine"], QLabel[role="lcdValue"], QLabel[role="queueNumber"],
QLabel[role="queueTitle"], QLabel[role="queueTime"], QListWidget#playerQueue QLabel[role="muted"] {
    color: #ffb43c; font-family: "Consolas", "Lucida Console", monospace; font-weight: 700;
}
QListWidget#playerQueue QLabel[role="muted"] { color: #c98a2e; font-weight: 600; }
QLabel[role="lcdLine"] { font-size: 10.5pt; }
QLabel[role="lcdValue"] { font-size: 15pt; }
QLabel[role="queueTitle"], QLabel[role="queueNumber"], QLabel[role="queueTime"] { font-size: 11pt; }
QLabel[role="playerTitle"][hero="true"] { font-size: 28pt; font-weight: 800; }
QLabel[role="time"] { font-size: 12pt; }
QLabel[role="deckCaption"] { color: #9d927e; font-size: 8pt; font-weight: 800; }
QLabel[role="cardTitle"] { color: #ece6da; font-size: 10pt; font-weight: 800; }
QListWidget#playerQueue {
    border: 3px solid #0b0b0c; border-radius: 8px; padding: 8px;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #24180a, stop:1 #130c04);
}
QListWidget#playerQueue::item { border-radius: 4px; }
QListWidget#playerQueue::item:selected, QListWidget#playerQueue::item:hover { background: #4a3210; }
QPushButton[kind="key"] { border-radius: 5px; padding: 0; }
QPushButton[kind="tab"] {
    color: #2a2a2c; padding: 7px 18px; border: 1px solid #1a1a1a; border-radius: 5px;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #e4e6e9, stop:0.5 #a9aeb5, stop:1 #e4e6e9);
}
QPushButton[kind="tab"]:checked {
    color: #2a1500;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ffb04a, stop:1 #e0700f);
}
QPushButton[kind="round"] {
    border-radius: 5px; padding: 0; border: 1px solid #1a1a1a;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #e4e6e9, stop:0.5 #a9aeb5, stop:1 #e4e6e9);
}
QPushButton[kind="link"] { color: #ffb43c; font-weight: 800; }
QPushButton[kind="link"]:hover { color: #ffd08a; }
QLineEdit#searchField { font-size: 11pt; padding: 12px 14px; border-width: 3px; }
QLineEdit#searchField:focus { border-color: #5a3a10; }
""",
    side_art="hifi-side.png",
    tagline="STEREO MUSIC DECK",
    status_tags=("ON AIR", "OFF AIR"),
    decor=frozenset(
        {
            "upper",
            "plate",
            "led",
            "screws",
            "lcd",
            "glow",
            "vu",
            "segments",
            "knob",
            "remaining",
            "no_chip",
            "keys",
        }
    ),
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
        "segmentLow": "#05d9e8",
        "segmentHigh": "#b537f2",
        "segmentOff": "#2a1450",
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
QLabel#appName, QLabel[role="title"], QLabel[role="statusTitle"], QLabel[role="trackTitle"],
QLabel[role="playerTitle"] {
    font-style: italic; font-weight: 900; color: #ff7ad9;
}
QLabel[role="playerTitle"] { font-size: 22pt; }
QLabel[role="eyebrow"] { color: #ff2a6d; }
QLabel[role="chip"] { border: 1px solid #b537f2; color: #ff7ad9; }
QLabel[role="time"] { color: #05d9e8; font-family: "Consolas", monospace; font-weight: 700; }
QPushButton[kind="transport"] { color: #05d9e8; }
QPushButton[kind="play"] {
    color: #ffffff; border: 3px solid #3a2a5a;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #ff2a6d, stop:1 #b537f2);
}
QPushButton[kind="play"]:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #ff4d86, stop:1 #c55cf5);
}
QPushButton[kind="play"]:disabled { background: transparent; color: #6b5a8a; }
QPushButton[kind="transport"]:disabled { color: #4a3a6a; }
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
QLabel#bigCover {
    border: 2px solid #ff2a6d; border-radius: 4px;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2a0b4a, stop:0.55 #b537f2, stop:0.56 #ff2a6d, stop:1 #120526);
}
QLabel#smallCover { border: 1px solid #b537f2; border-radius: 3px; }
QFrame#hero { background-color: #0d0221; border: 1px solid #ff2a6d; border-radius: 6px; }
QLabel#tagline { color: #05d9e8; font-size: 7pt; font-weight: 800; }
QLabel[role="sideSection"] { color: #05d9e8; }
QLabel[role="queueNumber"] { color: #7d6aa6; font-family: "Consolas", monospace; }
QLabel[role="queueTime"] { color: #05d9e8; font-family: "Consolas", monospace; font-weight: 700; }
QPushButton[kind="link"] { color: #ff2a6d; }
QPushButton[kind="link"]:hover { color: #ff7ad9; }
QPushButton[kind="tab"] { border: none; border-radius: 0; color: #b9a6dd; background: transparent; }
QPushButton[kind="tab"]:checked { color: #ff2a6d; border-bottom: 2px solid #ff2a6d; }
QComboBox#channelPick {
    border: 1px solid #05d9e8; border-radius: 16px; padding-left: 10px; min-width: 76px;
    padding-right: 10px; color: #05d9e8; font-weight: 700;
}
QComboBox#channelPick::drop-down { width: 0px; border: none; }
QComboBox#channelPick::down-arrow { image: none; width: 0px; }
""",
    side_art="synthwave-side.png",
    head_art="synthwave-head.png",
    hero_art="synthwave-hero-back.png",
    hero_front_art="synthwave-hero-front.png",
    tagline="RETRO WAVE EDITION",
    status_tags=("ONLINE", "OFFLINE"),
    decor=frozenset({"upper", "bars", "no_chip", "sunset", "zero", "mark"}),
)


def _look_colors(main: str, card: str, text: str, muted: str, line: str, *, dark: bool) -> dict:
    """The colors a painted look gives the rest of the program (dialogs, menus, tooltips)."""
    from PySide6.QtGui import QColor

    def mix(one: str, other: str, share: float) -> str:
        a, b = QColor(one), QColor(other)
        return QColor(
            round(a.red() * share + b.red() * (1 - share)),
            round(a.green() * share + b.green() * (1 - share)),
            round(a.blue() * share + b.blue() * (1 - share)),
        ).name()

    return {
        "sidebar": main,
        "main": main,
        "card": card,
        "input": mix(card, main, 0.6) if dark else "#ffffff",
        "button": mix(text, card, 0.08),
        "buttonHover": mix(text, card, 0.14),
        "buttonPressed": mix(text, card, 0.2),
        "buttonChecked": mix(text, card, 0.18),
        "border": line,
        "text": text,
        "muted": muted,
        "navHover": mix(text, main, 0.06),
        "rowHover": mix(text, card, 0.06),
    }


# The painted looks (gui/looks): the client window as its mockup.
_LOOK_STYLE = """
QWidget#root, QWidget#page { background: transparent; }
QFrame#card { background: transparent; border: none; }
QListWidget#queue { background: transparent; border: none; }
"""

_LOFI = Skin(
    "Lo-fi",
    dark=True,
    accent="#ffad5c",
    colors=_look_colors("#1a1724", "#25212f", "#f7eee6", "#b8abb9", "#3a3347", dark=True)
    | {"onAccent": "#1a1724"},
    style=_LOOK_STYLE,
    tagline="lo-fi radio · discord",
    look="lofi",
)

_VINYL = Skin(
    "Record",
    dark=False,
    accent="#e0452b",
    colors=_look_colors("#efe6d6", "#fbf6ec", "#1d1b18", "#6f675b", "#d9cdb8", dark=False),
    style=_LOOK_STYLE,
    tagline="RECORDS · DISCORD",
    look="vinyl",
)

_CASSETTE = Skin(
    "Cassette",
    dark=False,
    accent="#f0765a",
    colors=_look_colors("#f2eadf", "#fffdf8", "#2a2640", "#6c6680", "#e2d9cc", dark=False),
    style=_LOOK_STYLE,
    tagline="mixtape · discord",
    look="cassette",
)

_SKETCH = Skin(
    "Sketchbook",
    dark=False,
    accent="#2f5bd3",
    colors=_look_colors("#faf7f0", "#fffdf6", "#2d2d35", "#6b6b78", "#dedad0", dark=False),
    style=_LOOK_STYLE,
    tagline="sketchbook · discord",
    look="sketch",
)

# The skins in the order the picker lists them; None is the usual look.
SKINS: dict[str, Skin | None] = {
    STANDARD: None,
    "stage": _SCENE,
    "air": _AIR,
    "bento": _BENTO,
    "hifi": _HIFI,
    "synthwave": _SYNTH,
    "lofi": _LOFI,
    "vinyl": _VINYL,
    "cassette": _CASSETTE,
    "sketch": _SKETCH,
}
TITLES: dict[str, str] = {
    name: (skin.title if skin is not None else "Standard") for name, skin in SKINS.items()
}


def clean(value: str | None) -> str:
    value = (value or "").strip().lower()
    return value if value in SKINS else STANDARD
