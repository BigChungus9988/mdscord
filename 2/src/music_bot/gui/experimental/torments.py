"""The deliberately tiresome ways: a captcha, the volume in words and an installer."""

from __future__ import annotations

import difflib
import random

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QFont,
    QPainter,
    QPaintEvent,
    QPen,
)
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from ...core.i18n import language, t
from .. import theme
from .gadget import GADGET_W, Gadget, pixel_font, tint

# ----- 7. captcha -----


def make_problem(level: int, rng: random.Random) -> tuple[str, int]:
    """A sum to solve; louder levels get harder ones."""
    a, b = rng.randint(2, 9), rng.randint(2, 9)
    if level <= 0:
        return f"{a} + {b}", a + b
    if level == 1:
        return f"{a} × {b}", a * b
    c = rng.randint(2, 19)
    if level == 2:
        if rng.random() < 0.5:
            return f"{a} × {b} + {c}", a * b + c
        return f"{a} × {b} − {c}", a * b - c
    d = rng.randint(2, 9)
    return f"({a} + {b}) × {d} − {c}", (a + b) * d - c


CAPTCHA_UP = 10
CAPTCHA_DOWN = 10
CAPTCHA_FINE = 5


class Captcha(Gadget):
    NAME = "captcha"

    def __init__(self, seed: int | None = None) -> None:
        super().__init__()
        self.random = random.Random(seed)
        self.problem, self.answer = make_problem(0, self.random)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 10, 30, 10)
        layout.setSpacing(10)
        self.ask = QLabel(t("Prove you are not a robot to make it louder"))
        self.ask.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.ask.setObjectName("labMuted")
        layout.addWidget(self.ask)
        self.sum = QLabel()
        self.sum.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sum.setObjectName("labBig")
        layout.addWidget(self.sum)
        row = QHBoxLayout()
        self.field = QLineEdit()
        self.field.setPlaceholderText(t("Answer"))
        self.field.setMaximumWidth(140)
        self.field.returnPressed.connect(self.louder)
        row.addStretch(1)
        row.addWidget(self.field)
        self.louder_button = QPushButton("🔐 " + t("Louder +10"))
        self.louder_button.setObjectName("labAction")
        self.louder_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.louder_button.clicked.connect(self.louder)
        row.addWidget(self.louder_button)
        row.addStretch(1)
        layout.addLayout(row)
        self.quieter_button = QPushButton(t("Quieter −10 (no questions asked)"))
        self.quieter_button.setObjectName("labPlain")
        self.quieter_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.quieter_button.clicked.connect(self.quieter)
        layout.addWidget(self.quieter_button, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addStretch(1)
        self._new_problem()

    def hint(self) -> str:
        return t("The louder it already is, the harder the sum.")

    def level(self) -> int:
        return min(3, self.volume // 25)

    def _new_problem(self) -> None:
        self.problem, self.answer = make_problem(self.level(), self.random)
        self.sum.setText(f"{self.problem} = ?")
        self.field.clear()

    def show_volume(self, value: int) -> None:
        before = self.level()
        super().show_volume(value)
        if self.level() != before and not self.field.text():
            self._new_problem()

    def louder(self) -> None:
        typed = self.field.text().strip().replace("−", "-")
        if not typed:
            self.said.emit(t("Type the answer first"))
            self.field.setFocus()
            return
        try:
            right = int(typed) == self.answer
        except ValueError:
            right = False
        if right:
            self.said.emit(t("Correct! You are probably not a robot: +10"))
            self._want(self.volume + CAPTCHA_UP)
            self.volume = min(100, self.volume + CAPTCHA_UP)
        else:
            self.said.emit(t("Wrong, it was {answer}. Robots get quieter: −5", answer=self.answer))
            self._want(self.volume - CAPTCHA_FINE)
            self.volume = max(0, self.volume - CAPTCHA_FINE)
        self._new_problem()
        self.field.setFocus()

    def quieter(self) -> None:
        self.said.emit(t("Quieter needs no proof"))
        self._want(self.volume - CAPTCHA_DOWN)
        self.volume = max(0, self.volume - CAPTCHA_DOWN)

    def started(self) -> None:
        self.field.setFocus()


# ----- 13. volume in words -----

WORDS: dict[str, dict[str, int]] = {
    "ru": {
        "ноль": 0,
        "один": 1,
        "два": 2,
        "три": 3,
        "четыре": 4,
        "пять": 5,
        "шесть": 6,
        "семь": 7,
        "восемь": 8,
        "девять": 9,
        "десять": 10,
        "одиннадцать": 11,
        "двенадцать": 12,
        "тринадцать": 13,
        "четырнадцать": 14,
        "пятнадцать": 15,
        "шестнадцать": 16,
        "семнадцать": 17,
        "восемнадцать": 18,
        "девятнадцать": 19,
        "двадцать": 20,
        "тридцать": 30,
        "сорок": 40,
        "пятьдесят": 50,
        "шестьдесят": 60,
        "семьдесят": 70,
        "восемьдесят": 80,
        "девяносто": 90,
        "сто": 100,
    },
    "uk": {
        "нуль": 0,
        "один": 1,
        "два": 2,
        "три": 3,
        "чотири": 4,
        "п'ять": 5,
        "шість": 6,
        "сім": 7,
        "вісім": 8,
        "дев'ять": 9,
        "десять": 10,
        "одинадцять": 11,
        "дванадцять": 12,
        "тринадцять": 13,
        "чотирнадцять": 14,
        "п'ятнадцять": 15,
        "шістнадцять": 16,
        "сімнадцять": 17,
        "вісімнадцять": 18,
        "дев'ятнадцять": 19,
        "двадцять": 20,
        "тридцять": 30,
        "сорок": 40,
        "п'ятдесят": 50,
        "шістдесят": 60,
        "сімдесят": 70,
        "вісімдесят": 80,
        "дев'яносто": 90,
        "сто": 100,
    },
    "en": {
        "zero": 0,
        "one": 1,
        "two": 2,
        "three": 3,
        "four": 4,
        "five": 5,
        "six": 6,
        "seven": 7,
        "eight": 8,
        "nine": 9,
        "ten": 10,
        "eleven": 11,
        "twelve": 12,
        "thirteen": 13,
        "fourteen": 14,
        "fifteen": 15,
        "sixteen": 16,
        "seventeen": 17,
        "eighteen": 18,
        "nineteen": 19,
        "twenty": 20,
        "thirty": 30,
        "forty": 40,
        "fifty": 50,
        "sixty": 60,
        "seventy": 70,
        "eighty": 80,
        "ninety": 90,
        "hundred": 100,
    },
}


def _words_of(lang: str) -> dict[str, int]:
    return WORDS.get(lang, WORDS["en"])


def number_words(value: int, lang: str) -> str:
    """A level from 0 to 100 written out in words."""
    names = {number: word for word, number in _words_of(lang).items()}
    if value == 100 and names[100] == "hundred":
        return "one hundred"
    if value in names:
        return names[value]
    tens, units = divmod(value, 10)
    joint = "-" if lang not in ("ru", "uk") else " "
    return f"{names[tens * 10]}{joint}{names[units]}"


def read_words(text: str, lang: str) -> int:
    """The level written out in words; a WordsError says what is wrong with it."""
    words = _words_of(lang)
    clean = text.strip().lower().replace("ё", "е").replace("’", "'").replace("ʼ", "'")
    clean = clean.replace("`", "'").replace("-", " ")
    parts = clean.split()
    if words is WORDS["en"]:
        if parts[:2] == ["one", "hundred"] and len(parts) == 2:
            parts = ["hundred"]
        elif parts == ["hundred"]:
            raise WordsError(t("Say “one hundred”, not just “hundred”"))
    if not parts:
        raise WordsError(t("Write the volume in words"))
    if any(char.isdigit() for char in clean):
        raise WordsError(t("No digits! Only words, like a proper letter."))
    numbers = []
    for part in parts:
        if part not in words:
            close = difflib.get_close_matches(part, list(words), n=1, cutoff=0.6)
            if close:
                raise WordsError(
                    t(
                        "Spelling mistake: “{word}”. Did you mean “{right}”?",
                        word=part,
                        right=close[0],
                    )
                )
            raise WordsError(t("There is no such number as “{word}”", word=part))
        numbers.append(words[part])
    if len(numbers) == 1:
        return numbers[0]
    if len(numbers) == 2:
        tens, units = numbers
        if tens in range(20, 100, 10) and units in range(1, 10):
            return tens + units
    raise WordsError(t("Numbers aren't written like that"))


class WordsError(ValueError):
    pass


class Words(Gadget):
    """Type the volume in words, with a spelling check that forgives nothing."""

    NAME = "words"

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 10, 30, 10)
        layout.setSpacing(10)
        self.now = QLabel()
        self.now.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.now.setObjectName("labMuted")
        self.now.setWordWrap(True)
        layout.addWidget(self.now)
        self.field = QLineEdit()
        self.field.setPlaceholderText(t("For example: {example}", example=self._example()))
        self.field.returnPressed.connect(self.submit)
        layout.addWidget(self.field)
        self.set_button = QPushButton("✍ " + t("Set"))
        self.set_button.setObjectName("labAction")
        self.set_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_button.clicked.connect(self.submit)
        layout.addWidget(self.set_button, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addStretch(1)
        self.show_volume(self.volume)

    def _example(self) -> str:
        return number_words(73, language())

    def hint(self) -> str:
        return t("Write the volume out in words. Digits are not accepted, and neither are typos.")

    def show_volume(self, value: int) -> None:
        super().show_volume(value)
        self.now.setText(t("The volume now: {words}", words=number_words(value, language())))

    def submit(self) -> int | None:
        try:
            value = read_words(self.field.text(), language())
        except WordsError as problem:
            self.said.emit("❌ " + str(problem))
            self.field.setFocus()
            return None
        self.said.emit(
            t("Accepted: {words}. Beautifully written.", words=number_words(value, language()))
        )
        self._want(value)
        self.field.clear()
        return value

    def started(self) -> None:
        self.field.setFocus()


# ----- 14. the installer -----

INSTALL_SECONDS = 9.0  # how long an install takes if nothing rolls back
INSTALL_ROLLBACKS = 2  # at most this many setbacks per install
INSTALL_ROLLBACK_CHANCE = 0.04  # a tick's chance of one


def install_steps() -> tuple[str, ...]:
    return (
        t("Unpacking the decibels…"),
        t("Checking the percent signs…"),
        t("Registering the new volume with the system…"),
        t("Tuning the speakers…"),
        t("Removing the old volume…"),
        t("Almost done…"),
    )


def install_eta() -> tuple[str, ...]:
    return (
        t("About 3 minutes left"),
        t("About 1 minute left"),
        t("About 12 minutes left"),
        t("About 4 seconds left"),
        t("About 2 hours left"),
        t("Calculating the time left…"),
    )


class Installer(Gadget):
    """A new level has to be installed first, with a progress bar that lies about the time."""

    NAME = "installer"
    TICK_MS = 100

    def __init__(self, seed: int | None = None) -> None:
        super().__init__()
        self.random = random.Random(seed)
        self.target = 50
        self.progress: float | None = None  # 0 … 1 while installing
        self.rollbacks = 0
        self.eta = install_eta()[0]
        self._eta_left = 0.0
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 8, 24, 8)
        layout.setSpacing(8)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.choose_label = QLabel()
        self.choose_label.setObjectName("labMuted")
        row.addWidget(self.choose_label, stretch=1)
        self.less = QPushButton("−10")
        self.more = QPushButton("+10")
        for small in (self.less, self.more):
            small.setObjectName("labPlain")
            small.setCursor(Qt.CursorShape.PointingHandCursor)
        self.less.clicked.connect(lambda: self.choose(self.target - 10))
        self.more.clicked.connect(lambda: self.choose(self.target + 10))
        row.addWidget(self.less)
        row.addWidget(self.more)
        layout.addLayout(row)
        layout.addSpacing(100)  # the progress bar is painted here
        buttons = QHBoxLayout()
        self.install_button = QPushButton("💿 " + t("Install"))
        self.install_button.setObjectName("labAction")
        self.install_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.install_button.clicked.connect(self.install)
        self.cancel_button = QPushButton(t("Cancel"))
        self.cancel_button.setObjectName("labPlain")
        self.cancel_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.cancel_button.clicked.connect(self.cancel)
        buttons.addStretch(1)
        buttons.addWidget(self.install_button)
        buttons.addWidget(self.cancel_button)
        buttons.addStretch(1)
        layout.addLayout(buttons)
        layout.addStretch(1)
        self._timer = QTimer(self)
        self._timer.setInterval(self.TICK_MS)
        self._timer.timeout.connect(lambda: self.tick(self.TICK_MS / 1000))
        self.choose(50)
        self._buttons()  # Cancel only while installing

    def hint(self) -> str:
        return t("Pick a level and install it. Installing takes a while, like any good installer.")

    @property
    def installing(self) -> bool:
        return self.progress is not None

    def choose(self, value: int) -> None:
        self.target = max(0, min(100, value))
        self.choose_label.setText(t("New volume: {value}%", value=self.target))
        self.update()

    def _buttons(self) -> None:
        for button in (self.less, self.more, self.install_button):
            button.setEnabled(not self.installing)
        self.cancel_button.setVisible(self.installing)

    def install(self) -> None:
        if self.installing:
            return
        self.progress = 0.0
        self.rollbacks = 0
        self.eta = install_eta()[0]
        self._eta_left = 1.5
        self._buttons()
        self.said.emit(t("Installing volume {value}%…", value=self.target))
        self._timer.start()
        self.update()

    def cancel(self, *, quietly: bool = False) -> None:
        if not self.installing:
            return
        self._timer.stop()
        self.progress = None
        self._buttons()
        if not quietly:
            self.said.emit(t("Install cancelled. The old volume stays."))
        self.update()

    def stopped(self) -> None:
        self.cancel(quietly=True)

    def step_text(self) -> str:
        steps = install_steps()
        if self.progress is None:
            return ""
        return steps[min(len(steps) - 1, int(self.progress * len(steps)))]

    def tick(self, dt: float) -> None:
        if self.progress is None:
            return
        if (
            self.rollbacks < INSTALL_ROLLBACKS
            and 0.2 < self.progress < 0.95
            and self.random.random() < INSTALL_ROLLBACK_CHANCE
        ):
            self.rollbacks += 1
            self.progress = max(0.0, self.progress - self.random.uniform(0.1, 0.25))
            self.said.emit(t("Something went wrong. Rolling back a little…"))
        else:
            self.progress += dt / INSTALL_SECONDS * self.random.uniform(0.3, 1.7)
        self._eta_left -= dt
        if self._eta_left <= 0:
            self.eta = self.random.choice(install_eta())
            self._eta_left = self.random.uniform(1.0, 2.5)
        if self.progress >= 1:
            self.finish()
        self.update()

    def finish(self) -> None:
        self._timer.stop()
        self.progress = None
        self._buttons()
        self.said.emit(
            t("Volume {value}% installed. A restart is not needed (this time).", value=self.target)
        )
        self._want(self.target)
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        bar = QRectF(24, 64, GADGET_W - 48, 26)
        p.setBrush(QColor(theme.BG_INPUT))
        p.setPen(QPen(QColor(theme.BORDER), 1))
        p.drawRoundedRect(bar, 6, 6)
        share = self.progress if self.progress is not None else 0.0
        if share > 0:
            fill = QRectF(
                bar.left() + 2, bar.top() + 2, (bar.width() - 4) * min(1.0, share), bar.height() - 4
            )
            p.setBrush(QColor(theme.GREEN))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRoundedRect(fill, 4, 4)
            # the old-school blocks
            p.setPen(QPen(tint("#ffffff", 70), 2))
            x = fill.left() + 12
            while x < fill.right():
                p.drawLine(QPointF(x, fill.top()), QPointF(x, fill.bottom()))
                x += 12
        p.setPen(QColor(theme.TEXT))
        p.setFont(pixel_font(self, 13, QFont.Weight.Bold))
        p.drawText(bar, Qt.AlignmentFlag.AlignCenter, f"{round(share * 100)}%")
        p.setFont(pixel_font(self, 12))
        p.setPen(QColor(theme.MUTED))
        if self.installing:
            p.drawText(
                QRectF(24, 96, bar.width(), 18), Qt.AlignmentFlag.AlignLeft, self.step_text()
            )
            p.drawText(
                QRectF(24, 114, bar.width(), 18), Qt.AlignmentFlag.AlignLeft, "⏱ " + self.eta
            )
        else:
            p.drawText(
                QRectF(24, 96, bar.width(), 18),
                Qt.AlignmentFlag.AlignLeft,
                t("Installed: {value}%", value=self.volume),
            )
        p.end()
