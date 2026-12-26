"""The skip survey of the experimental version: Next asks why first.

A press on Next (the runaway one) opens a small window with six questions, one at a time.
The track is skipped only once all of them are answered and sent; the ✕ or Esc closes the
window and the song plays on. Nothing that is answered is kept anywhere. The media keys and
the tray menu skip as usual.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

from PySide6.QtCore import QPoint, QRectF, Qt, Signal
from PySide6.QtGui import (
    QCloseEvent,
    QColor,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPen,
    QResizeEvent,
)
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ...core.i18n import t
from .. import theme
from .lab import CloseButton, lab_style

if TYPE_CHECKING:
    from ..playback import PlaybackPanel

SURVEY_W = 440
FEELINGS_LEAST = 20  # characters the feelings need
SCALE = 10  # the rating goes from 1 to this


@dataclass(frozen=True)
class Question:
    kind: str  # "choice", "scale", "text" or "check"
    text: str
    options: tuple[str, ...] = ()
    note: str = ""


def questions() -> tuple[Question, ...]:
    """The six questions, in the language of the moment."""
    return (
        Question(
            "choice",
            t("What exactly didn't you like?"),
            (t("The tune"), t("The words"), t("That it exists at all"), t("My finger slipped")),
        ),
        Question(
            "scale",
            t("Rate the song from 1 to 10"),
            note=t("1 is the best and 10 the worst. Or the other way round: we haven't decided."),
        ),
        Question(
            "choice",
            t("How often do you skip songs?"),
            (t("Never"), t("Sometimes"), t("Only this one"), t("I skip for a living")),
        ),
        Question(
            "text",
            t("Describe your feelings"),
            note=t("At least {count} characters.", count=FEELINGS_LEAST),
        ),
        Question(
            "choice",
            t("Would you recommend this song to a friend you don't like?"),
            (t("Yes"), t("No"), t("Only on Tuesdays")),
        ),
        Question(
            "check",
            t("Are you sure you want to skip it?"),
            (t("Yes, I'm sure and I take full responsibility for my choice"),),
        ),
    )


class _ClickLabel(QLabel):
    """Words that tick their box when clicked, as a check box's own text would."""

    def __init__(self, text: str, clicked: Callable[[], object]) -> None:
        super().__init__(text)
        self._clicked = clicked
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._clicked()


class _Page(QWidget):
    """One question and its answer."""

    answered = Signal()

    def __init__(self, question: Question) -> None:
        super().__init__()
        self.question = question
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        text = QLabel(question.text)
        text.setObjectName("surveyQuestion")
        text.setWordWrap(True)
        layout.addWidget(text)
        self.group: QButtonGroup | None = None
        self.field: QLineEdit | None = None
        self.box: QCheckBox | None = None
        self.counter: QLabel | None = None
        if question.kind in ("choice", "scale"):
            self.group = QButtonGroup(self)
            self.group.setExclusive(True)
            grid = QGridLayout()
            grid.setSpacing(6)
            labels = (
                question.options
                if question.kind == "choice"
                else tuple(str(n) for n in range(1, SCALE + 1))
            )
            columns = 2 if question.kind == "choice" else SCALE
            for index, label in enumerate(labels):
                choice = QPushButton(label)
                choice.setObjectName("labPlain")
                choice.setCheckable(True)
                choice.setCursor(Qt.CursorShape.PointingHandCursor)
                if question.kind == "scale":
                    choice.setFixedSize(36, 36)
                    choice.setStyleSheet("padding: 0px;")
                self.group.addButton(choice, index)
                grid.addWidget(choice, *divmod(index, columns))
            self.group.idClicked.connect(lambda _id: self.answered.emit())
            layout.addLayout(grid)
        elif question.kind == "text":
            self.field = QLineEdit()
            self.field.setMinimumHeight(42)
            self.field.setPlaceholderText(t("My feelings are…"))
            self.field.textChanged.connect(self._typed)
            layout.addWidget(self.field)
            self.counter = QLabel()
            self.counter.setObjectName("labMuted")
            layout.addWidget(self.counter)
            self._typed("")
        else:
            # the box and its words apart: a check box's own text does not wrap
            row = QHBoxLayout()
            row.setSpacing(8)
            self.box = QCheckBox()
            self.box.setCursor(Qt.CursorShape.PointingHandCursor)
            self.box.setAccessibleName(question.options[0])
            self.box.toggled.connect(lambda _on: self.answered.emit())
            row.addWidget(self.box, alignment=Qt.AlignmentFlag.AlignTop)
            words = _ClickLabel(question.options[0], self.box.toggle)
            words.setObjectName("surveyAnswer")
            words.setWordWrap(True)
            row.addWidget(words, stretch=1)
            layout.addLayout(row)
        if question.note:
            note = QLabel(question.note)
            note.setObjectName("labMuted")
            note.setWordWrap(True)
            layout.addWidget(note)
        layout.addStretch(1)

    def _typed(self, text: str) -> None:
        left = FEELINGS_LEAST - len(text.strip())
        if self.counter is not None:
            self.counter.setText(t("{count} more characters", count=left) if left > 0 else "✓")
        self.answered.emit()

    def done(self) -> bool:
        if self.group is not None:
            return self.group.checkedId() >= 0
        if self.field is not None:
            return len(self.field.text().strip()) >= FEELINGS_LEAST
        return self.box is not None and self.box.isChecked()


class SkipSurvey(QWidget):
    """The survey window. `finished` says True once it was sent, False when closed."""

    finished = Signal(bool)

    def __init__(self, panel: PlaybackPanel) -> None:
        super().__init__(panel, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint)
        self.panel = panel
        self.setObjectName("skipSurvey")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.setWindowTitle("📋")
        self.sent = False
        self._said = False  # finished was emitted
        self._drag: QPoint | None = None
        self.setStyleSheet(
            lab_style()
            + f"""
            QLabel#surveyQuestion {{ color: {theme.TEXT}; font-size: 16px; font-weight: 700; }}
            QLabel#surveyAnswer {{ color: {theme.TEXT}; font-size: 14px; }}
            QLineEdit {{ font-size: 15px; }}
            QLabel#surveyBar {{ background: {theme.BORDER}; border-radius: 3px; }}
            QLabel#surveyFill {{ background: {theme.ACCENT}; border-radius: 3px; }}
            """
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 14, 20, 16)
        layout.setSpacing(10)
        head = QHBoxLayout()
        title = QLabel("📋 " + t("Why didn't you like the song?"))
        title.setObjectName("labTitle")
        title.setWordWrap(True)
        head.addWidget(title, stretch=1)
        self.close_button = CloseButton()
        self.close_button.setToolTip(t("Close (Esc): the song keeps playing"))
        self.close_button.clicked.connect(self.close)
        head.addWidget(self.close_button, alignment=Qt.AlignmentFlag.AlignTop)
        layout.addLayout(head)
        lead = QLabel(t("Help us get better: six short questions, then the song is skipped."))
        lead.setObjectName("labMuted")
        lead.setWordWrap(True)
        layout.addWidget(lead)
        self.progress = QLabel()
        self.progress.setObjectName("labMuted")
        layout.addWidget(self.progress)
        self.bar = QLabel()
        self.bar.setObjectName("surveyBar")
        self.bar.setFixedHeight(6)
        self.fill = QLabel(self.bar)
        self.fill.setObjectName("surveyFill")
        layout.addWidget(self.bar)
        self.pages = QStackedWidget()
        for question in questions():
            page = _Page(question)
            page.answered.connect(self._show_buttons)
            self.pages.addWidget(page)
        layout.addWidget(self.pages)
        buttons = QHBoxLayout()
        self.back = QPushButton(t("Back"))
        self.back.setObjectName("labPlain")
        self.back.setCursor(Qt.CursorShape.PointingHandCursor)
        self.back.clicked.connect(lambda: self.go(self.pages.currentIndex() - 1))
        buttons.addWidget(self.back)
        buttons.addStretch(1)
        self.forward = QPushButton()
        self.forward.setObjectName("labAction")
        self.forward.setCursor(Qt.CursorShape.PointingHandCursor)
        self.forward.clicked.connect(self._forward)
        buttons.addWidget(self.forward)
        layout.addLayout(buttons)
        self.setFixedWidth(SURVEY_W)
        self.go(0)

    # the questions

    def page(self) -> _Page:
        widget = self.pages.currentWidget()
        assert isinstance(widget, _Page)
        return widget

    def go(self, index: int) -> None:
        index = max(0, min(self.pages.count() - 1, index))
        self.pages.setCurrentIndex(index)
        total = self.pages.count()
        self.progress.setText(t("Question {number} of {total}", number=index + 1, total=total))
        self._show_buttons()

    def last(self) -> bool:
        return self.pages.currentIndex() == self.pages.count() - 1

    def _show_buttons(self) -> None:
        index = self.pages.currentIndex()
        self.back.setVisible(index > 0)
        self.forward.setText(t("Send and skip") if self.last() else t("Next question"))
        self.forward.setEnabled(self.page().done())
        self.adjustSize()
        self._fill_bar()

    def _forward(self) -> None:
        if not self.page().done():
            return
        if self.last():
            self.sent = True
            self.close()
        else:
            self.go(self.pages.currentIndex() + 1)

    # the window

    def place_near(self, widget: QWidget) -> None:
        """Open beside `widget` (the Next button), inside the screen."""
        self.adjustSize()
        size = self.sizeHint().expandedTo(self.size())
        spot = widget.mapToGlobal(QPoint(widget.width() // 2, widget.height() + 12))
        x, y = spot.x() - size.width() // 2, spot.y()
        screen = widget.screen() or QApplication.primaryScreen()
        if screen is not None:
            room = screen.availableGeometry()
            if y + size.height() > room.bottom():
                y = widget.mapToGlobal(QPoint(0, 0)).y() - size.height() - 12
            x = max(room.left(), min(x, room.right() - size.width()))
            y = max(room.top(), min(y, room.bottom() - size.height()))
        self.move(x, y)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._fill_bar()

    def _fill_bar(self) -> None:
        """The progress bar: the share of the questions reached so far."""
        share = (self.pages.currentIndex() + 1) / self.pages.count()
        self.fill.setGeometry(0, 0, round(self.bar.width() * share), 6)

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

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.close()
            return
        super().keyPressEvent(event)

    def closeEvent(self, event: QCloseEvent) -> None:
        if not self._said:
            self._said = True
            self.finished.emit(self.sent)
        super().closeEvent(event)


def current_track(panel: PlaybackPanel) -> str:
    """Which track plays now ("" for none): the survey skips only the one it asked about."""
    state = panel._state
    current = state.current if state is not None else None
    return current.id if current is not None else ""


__all__ = ["SkipSurvey", "current_track", "questions"]
