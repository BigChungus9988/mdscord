"""The log card on the Bot page: the window's events and the log files, with a filter."""

import re
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Literal

from PySide6.QtCore import QTimer, Signal
from PySide6.QtGui import QColor, QShowEvent, QTextCharFormat, QTextCursor
from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QPlainTextEdit

from ..core.i18n import t
from ..host.runner import Severity
from . import theme
from .widgets import Card, Picker, button, label

LevelFilter = Literal["all", "warning", "error"]

EVENTS = "events"
# The files the bot and the launcher write, in the order they are offered.
LOG_FILES = ("bot.log", "launcher.log", "setup.log")
# Only the end of a big file is shown: the start is old news and slows the window down.
TAIL_BYTES = 256 * 1024
MAX_LINES = 2000
_LEVEL = re.compile(r"\[(DEBUG|INFO|WARNING|ERROR|CRITICAL)\s*\]")
_SEVERITIES: dict[str, Severity] = {
    "DEBUG": "info",
    "INFO": "info",
    "WARNING": "warning",
    "ERROR": "error",
    "CRITICAL": "error",
}
# setup.log is written by MusicBot.exe without levels: its failures are known by how they start.
# A line like this sets the level for the lines under it, up to the next "[date]" header.
_SETUP_PREFIXES: tuple[tuple[str, Severity], ...] = (
    ("ERROR:", "error"),
    ("The window closed right after it started", "error"),
    ("Could not put the old code back", "error"),
    ("Update check failed", "warning"),
    ("Update download failed", "warning"),
    ("Update install failed", "warning"),
    ("Could not delete the old code", "warning"),
)
_RANK: dict[Severity, int] = {"info": 0, "warning": 1, "error": 2}
_NEEDED: dict[LevelFilter, int] = {"all": 0, "warning": 1, "error": 2}


def read_tail(path: Path, limit: int = TAIL_BYTES) -> list[str]:
    """The last lines of a log file, or nothing when there is no such file yet."""
    try:
        with path.open("rb") as file:
            size = file.seek(0, 2)
            file.seek(max(0, size - limit))
            data = file.read()
    except OSError:
        return []
    lines = data.decode("utf-8", errors="replace").splitlines()
    if size > limit and lines:
        lines = lines[1:]  # the first line was cut in the middle
    return lines[-MAX_LINES:]


def with_levels(lines: Sequence[str]) -> list[tuple[str, Severity]]:
    """Each line with its level; lines without one (a traceback) belong to the line above."""
    current: Severity = "info"
    result: list[tuple[str, Severity]] = []
    for line in lines:
        if line.startswith("["):
            found = _LEVEL.search(line)
            current = _SEVERITIES[found.group(1)] if found else "info"
        else:
            for prefix, severity in _SETUP_PREFIXES:
                if line.startswith(prefix):
                    current = severity
                    break
        result.append((line, current))
    return result


def shown(severity: Severity, text: str, level: LevelFilter, query: str) -> bool:
    return _RANK[severity] >= _NEEDED[level] and query.casefold() in text.casefold()


class LogCard(Card):
    """Events of this window or a log file, filtered by level and by text."""

    open_folder_requested = Signal()

    def __init__(self) -> None:
        super().__init__(t("Logs"))
        self.folder = Path("logs")
        # What was added to the events, to show it again after a language switch.
        self.history: list[tuple[str, str, Severity]] = []
        self._file_lines: list[tuple[str, Severity]] = []
        self._file_mark: tuple[float, int] | None = None

        controls = QHBoxLayout()
        controls.setSpacing(8)
        self.source = Picker()
        self.source.addItem(t("Events"), EVENTS)
        for name in LOG_FILES:
            self.source.addItem(name, name)
        self.source.setToolTip(
            t(
                "Events: what this window saw. bot.log: the bot and FFmpeg. launcher.log: starts "
                "and restarts. setup.log: installing and updating the code."
            )
        )
        self.level = Picker()
        self.level.addItem(t("Everything"), "all")
        self.level.addItem(t("Warnings and errors"), "warning")
        self.level.addItem(t("Errors only"), "error")
        self.query = QLineEdit()
        self.query.setPlaceholderText(t("Filter by text"))
        self.query.setClearButtonEnabled(True)
        controls.addWidget(self.source)
        controls.addWidget(self.level)
        controls.addWidget(self.query, stretch=1)
        self.body.addLayout(controls)

        self.view = QPlainTextEdit()
        self.view.setReadOnly(True)
        self.view.setMaximumBlockCount(MAX_LINES)
        self.view.setMinimumHeight(180)
        self.body.addWidget(self.view, stretch=1)

        footer = QHBoxLayout()
        self.note = label(role="muted")
        footer.addWidget(self.note, stretch=1)
        open_folder = button(t("Open logs folder"), kind="link")
        open_folder.clicked.connect(self.open_folder_requested)
        footer.addWidget(open_folder)
        self.body.addLayout(footer)

        self.source.currentIndexChanged.connect(self._source_changed)
        self.level.currentIndexChanged.connect(self.show_lines)
        self.query.textChanged.connect(self.show_lines)
        # A log file grows while the bot runs; it is read again while it is on screen.
        self.timer = QTimer(self)
        self.timer.setInterval(2000)
        self.timer.timeout.connect(self.reload_file)
        self._source_changed()

    # ----- what to show -----

    @property
    def source_name(self) -> str:
        return str(self.source.currentData())

    def set_folder(self, folder: Path) -> None:
        self.folder = folder
        self._file_mark = None
        self.reload_file()

    def add_event(self, text: str, severity: Severity = "info", stamp: str | None = None) -> None:
        stamp = stamp or time.strftime("%H:%M:%S")
        self.history.append((stamp, text, severity))
        del self.history[:-500]
        if self.source_name == EVENTS and shown(severity, text, *self._filter()):
            cursor = QTextCursor(self.view.document())
            cursor.movePosition(QTextCursor.MoveOperation.End)
            self._write(cursor, stamp, text, severity, first=self.view.document().isEmpty())
            bar = self.view.verticalScrollBar()
            bar.setValue(bar.maximum())

    def reload_file(self) -> None:
        """Read the chosen log file again, if it changed since the last time."""
        if self.source_name == EVENTS:
            return
        if not self.isVisible() and self._file_lines:
            # Off screen (another page): read it when it shows again (see showEvent). Reading
            # and drawing it every two seconds made the whole window stutter.
            self._file_mark = None
            return
        path = self.folder / self.source_name
        try:
            info = path.stat()
            mark = (info.st_mtime, info.st_size)
        except OSError:
            mark = None
        if mark == self._file_mark and self._file_lines:
            return
        self._file_mark = mark
        self._file_lines = with_levels(read_tail(path))
        # Follow the end only for someone at the end: whoever scrolled up is reading older lines.
        bar = self.view.verticalScrollBar()
        at_end, place = bar.value() >= bar.maximum(), bar.value()
        self.show_lines()
        if not at_end:
            bar.setValue(min(place, bar.maximum()))

    def show_lines(self) -> None:
        level, query = self._filter()
        rows: list[tuple[str, str, Severity]]
        if self.source_name == EVENTS:
            rows = [(stamp, text, severity) for stamp, text, severity in self.history]
            empty = t("What happens with the bot will show up here.")
        else:
            rows = [("", text, severity) for text, severity in self._file_lines]
            empty = t("Nothing here yet.")
        if rows and (level != "all" or query):
            empty = t("No lines match the filter.")
        self.view.setPlaceholderText(empty)
        self.view.setUpdatesEnabled(False)
        self.view.clear()
        # Through a cursor, not line by line as HTML: that took a fifth of a second for a full
        # log, every two seconds while the bot wrote to it.
        cursor = QTextCursor(self.view.document())
        cursor.beginEditBlock()
        first = True
        for stamp, text, severity in rows:
            if shown(severity, text, level, query):
                self._write(cursor, stamp, text, severity, first=first)
                first = False
        cursor.endEditBlock()
        self.view.setUpdatesEnabled(True)
        bar = self.view.verticalScrollBar()
        bar.setValue(bar.maximum())

    def line_count(self) -> int:
        return 0 if self.view.document().isEmpty() else self.view.document().blockCount()

    # ----- inside -----

    def _filter(self) -> tuple[LevelFilter, str]:
        level: LevelFilter = self.level.currentData()
        return level, self.query.text().strip()

    def _source_changed(self) -> None:
        if self.source_name == EVENTS:
            self.timer.stop()
            self.note.setText(t("Events of this window since it opened."))
        else:
            self._file_mark = None
            self._file_lines = []
            self.reload_file()
            self.timer.start()
            self.note.setText(t("The end of {name}, updated by itself.", name=self.source_name))
        self.show_lines()

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        if self.source_name != EVENTS:
            self.reload_file()  # it may have grown while another page was shown

    @staticmethod
    def _write(
        cursor: QTextCursor, stamp: str, text: str, severity: Severity, *, first: bool
    ) -> None:
        """One line at the cursor: the time in grey, the text in its level's color."""
        colors = {"info": theme.TEXT, "warning": theme.AMBER, "error": theme.RED}
        if not first:
            cursor.insertBlock()
        if stamp:
            cursor.insertText(stamp + "\u00a0\u00a0", _color(theme.GRAY))
        cursor.insertText(text, _color(colors[severity]))


def _color(color: str) -> QTextCharFormat:
    form = QTextCharFormat()
    form.setForeground(QColor(color))
    return form
