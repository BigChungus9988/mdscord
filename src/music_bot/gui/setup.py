"""Setup steps: token, invite, cookies and start in one place, one step at a time."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QLineEdit,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..core.i18n import t
from .widgets import ResultLabel, ResultState, button, label

STEPS = 4


class SetupDialog(QDialog):
    """A guide through the first start. It only asks; the main window does the work."""

    open_portal_requested = Signal()
    save_token_requested = Signal(str)
    invite_requested = Signal()
    take_cookies_requested = Signal()
    finished_setup = Signal(bool, bool)  # start the bot now, create a desktop shortcut

    def __init__(self, parent: QWidget | None = None, *, has_token: bool = False) -> None:
        super().__init__(parent)
        self.setObjectName("setup")
        self.setWindowTitle(t("Setup steps"))
        self.setMinimumWidth(560)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 20)
        layout.setSpacing(14)
        self.step_line = label(role="muted")
        layout.addWidget(self.step_line)
        self.step_title = label(role="title")
        layout.addWidget(self.step_title)
        self.steps = QStackedWidget()
        layout.addWidget(self.steps, stretch=1)
        self._titles: list[str] = []
        self._add_token_step(has_token)
        self._add_invite_step()
        self._add_cookies_step()
        self._add_start_step()

        buttons = QHBoxLayout()
        self.back = button(t("Back"))
        self.back.clicked.connect(lambda: self.go_to(self.steps.currentIndex() - 1))
        buttons.addWidget(self.back)
        buttons.addStretch(1)
        self.later = button(t("Not now"), kind="link")
        self.later.clicked.connect(self.reject)
        buttons.addWidget(self.later)
        self.next = button(t("Next"), kind="primary")
        self.next.clicked.connect(self._forward)
        buttons.addWidget(self.next)
        layout.addLayout(buttons)
        self._token_saved = has_token
        self.go_to(0 if not has_token else 1)

    # ----- steps -----

    def _page(self, title: str) -> QVBoxLayout:
        page = QWidget()
        body = QVBoxLayout(page)
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(12)
        self.steps.addWidget(page)
        self._titles.append(title)
        return body

    def _add_token_step(self, has_token: bool) -> None:
        body = self._page(t("Bot token"))
        body.addWidget(
            label(
                t(
                    "The token is the bot's password. Discord gives it for free: open the "
                    "developer site, press New Application, then on the Bot page press Reset "
                    "Token and Copy."
                ),
                role="muted",
            )
        )
        portal = button(t("Open the Discord developer site"))
        portal.clicked.connect(self.open_portal_requested)
        body.addWidget(portal, alignment=Qt.AlignmentFlag.AlignLeft)
        row = QHBoxLayout()
        self.token_field = QLineEdit()
        self.token_field.setEchoMode(QLineEdit.EchoMode.Password)
        self.token_field.setPlaceholderText(
            t("A token is already saved") if has_token else t("Paste the token here")
        )
        self.token_field.returnPressed.connect(self._save_token)
        row.addWidget(self.token_field, stretch=1)
        self.save_token = button(t("Check and save"), kind="primary")
        self.save_token.clicked.connect(self._save_token)
        row.addWidget(self.save_token)
        body.addLayout(row)
        self.token_result = ResultLabel()
        body.addWidget(self.token_result)
        body.addStretch(1)

    def _add_invite_step(self) -> None:
        body = self._page(t("Invite the bot to your server"))
        body.addWidget(
            label(
                t(
                    "The link opens in the browser. Choose your server and press “Authorize”. "
                    "This is needed once; skip it if the bot is already on the server."
                ),
                role="muted",
            )
        )
        invite = button(t("Invite to server"))
        invite.clicked.connect(self.invite_requested)
        body.addWidget(invite, alignment=Qt.AlignmentFlag.AlignLeft)
        self.invite_result = ResultLabel()
        body.addWidget(self.invite_result)
        body.addStretch(1)

    def _add_cookies_step(self) -> None:
        body = self._page(t("YouTube cookies (optional)"))
        body.addWidget(
            label(
                t(
                    "Needed only if YouTube asks the bot to sign in. You can skip this step "
                    "and do it later on the Settings page."
                ),
                role="muted",
            )
        )
        self.cookies_status = label()
        body.addWidget(self.cookies_status)
        self.take_cookies = button(t("Take cookies from Firefox"))
        self.take_cookies.clicked.connect(self.take_cookies_requested)
        body.addWidget(self.take_cookies, alignment=Qt.AlignmentFlag.AlignLeft)
        self.cookies_result = ResultLabel()
        body.addWidget(self.cookies_result)
        body.addWidget(
            label(
                t(
                    "The cookies are encrypted with Windows and can be decrypted only under "
                    "your Windows account on this computer. Details are on the Settings page."
                ),
                role="muted",
            )
        )
        body.addStretch(1)

    def _add_start_step(self) -> None:
        body = self._page(t("Start"))
        body.addWidget(
            label(
                t(
                    "Everything is ready. Press Finish to start the bot, then type /play and a "
                    "song name in a Discord chat while you are in a voice channel."
                ),
                role="muted",
            )
        )
        self.start_now = QCheckBox(t("Start the bot now"))
        self.start_now.setChecked(True)
        body.addWidget(self.start_now)
        self.shortcut = QCheckBox(t("Create a Music Bot shortcut on the desktop"))
        body.addWidget(self.shortcut)
        body.addStretch(1)

    # ----- navigation -----

    def go_to(self, index: int) -> None:
        index = min(max(index, 0), STEPS - 1)
        self.steps.setCurrentIndex(index)
        self.step_line.setText(t("Step {number} of {total}", number=index + 1, total=STEPS))
        self.step_title.setText(self._titles[index])
        self.back.setVisible(index > 0)
        last = index == STEPS - 1
        self.next.setText(t("Finish") if last else t("Next"))
        self.next.setEnabled(index != 0 or self._token_saved)

    def _forward(self) -> None:
        index = self.steps.currentIndex()
        if index == STEPS - 1:
            self.finished_setup.emit(self.start_now.isChecked(), self.shortcut.isChecked())
            self.accept()
        else:
            self.go_to(index + 1)

    def _save_token(self) -> None:
        if self.token_field.text().strip():
            self.save_token_requested.emit(self.token_field.text())

    # ----- what the window reports back -----

    def set_token_busy(self, busy: bool) -> None:
        self.save_token.setEnabled(not busy)
        self.token_field.setEnabled(not busy)

    def show_token_result(self, state: ResultState, text: str) -> None:
        self.token_result.show_result(state, text)

    def mark_token_saved(self) -> None:
        self._token_saved = True
        self.token_field.clear()
        self.token_field.setPlaceholderText(t("A token is already saved"))
        if self.steps.currentIndex() == 0:
            self.next.setEnabled(True)

    def show_cookies(self, status: str, *, can_take: bool) -> None:
        self.cookies_status.setText(status)
        self.take_cookies.setEnabled(can_take)
