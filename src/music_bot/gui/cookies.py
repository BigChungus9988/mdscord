"""YouTube cookies taken from Firefox: what is saved, and the box with its two buttons.

The main window shows the box on its Settings page; the client window opens it in a small
window of its own from the footer.
"""

from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import QDialog, QHBoxLayout, QVBoxLayout, QWidget

from ..core.i18n import t
from ..host import dpapi, youtube_cookies
from .widgets import ResultLabel, button, label


def saved_cookies_state(path: Path, chosen_file: Path | None = None) -> tuple[str, bool, bool]:
    """What to show about the saved cookies, whether they can be taken, whether saved."""
    on_windows = dpapi.available()
    if not path.is_file():
        status = t("No cookies taken.") if on_windows else t("Works only on Windows.")
        return status, on_windows, False
    try:
        info = youtube_cookies.read_info(path)
    except youtube_cookies.CookieError as error:
        return str(error), on_windows, True
    status = t(
        "Taken from {browser} on {date}: {count} cookies. The bot uses them.",
        browser=info.browser,
        date=info.taken.astimezone().strftime("%Y-%m-%d %H:%M"),
        count=info.count,
    )
    if chosen_file is not None:
        status += " " + t("The cookies file chosen above is not used while these are saved.")
    return status, on_windows, True


def cookies_failed_text(error: Exception) -> str:
    if isinstance(error, youtube_cookies.CookieError):
        return str(error)
    return t("Could not take the cookies: {error}", error=error)


class CookiesBox(QWidget):
    """The hint, what is saved now, the two buttons and the result line."""

    take_requested = Signal()
    delete_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        body = QVBoxLayout(self)
        body.setContentsMargins(0, 0, 0, 0)
        body.addWidget(
            label(
                t(
                    "Needed only if YouTube asks the bot to sign in. Sign in to YouTube in "
                    "Firefox, better with a spare account, then press the button."
                ),
                role="muted",
            )
        )
        self.status = label("")
        body.addWidget(self.status)
        row = QHBoxLayout()
        self.take = button(t("Take cookies from Firefox"), kind="primary")
        self.take.clicked.connect(self.take_requested)
        row.addWidget(self.take)
        self.delete = button(t("Delete cookies"))
        self.delete.clicked.connect(self.delete_requested)
        row.addWidget(self.delete)
        row.addStretch(1)
        body.addLayout(row)
        self.result = ResultLabel()
        body.addWidget(self.result)
        body.addWidget(
            label(
                t(
                    "Only YouTube's cookies are taken. They are encrypted with Windows (DPAPI) "
                    "and kept only in the program folder on this computer, and the bot sends "
                    "them only to YouTube. The file cannot be decrypted on another computer or "
                    "under another Windows account. Programs running under your own Windows "
                    "account can decrypt it: that is how the bot reads it."
                ),
                role="muted",
            )
        )
        body.addWidget(
            label(
                t(
                    "Only Firefox works: Chrome and Edge don't let other programs read their "
                    "cookies on Windows."
                ),
                role="muted",
            )
        )

    def show_saved(self, status: str, *, can_take: bool, saved: bool) -> None:
        """What is saved now, and which of the two buttons can be pressed."""
        self.status.setText(status)
        self.take.setEnabled(can_take)
        self.delete.setEnabled(saved)


class CookiesDialog(QDialog):
    """The client window's small window for the cookies."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setObjectName("setup")  # styled as the main window's setup steps
        self.setWindowTitle(t("YouTube cookies"))
        self.setMinimumWidth(440)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 18)
        layout.setSpacing(12)
        layout.addWidget(label(t("YouTube cookies"), role="title"))
        self.box = CookiesBox()
        layout.addWidget(self.box)
        layout.addStretch(1)
        row = QHBoxLayout()
        row.addStretch(1)
        close = button(t("Done"))
        close.clicked.connect(self.close)
        row.addWidget(close)
        layout.addLayout(row)
        self.resize(480, self.heightForWidth(480))

    def resizeEvent(self, event: QResizeEvent) -> None:
        """Wrapped lines need more height in a narrower window: never let them overlap."""
        super().resizeEvent(event)
        layout = self.layout()
        if layout is not None:
            self.setMinimumHeight(layout.totalHeightForWidth(self.width()))
