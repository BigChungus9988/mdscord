"""The pages of the control window. They only show things and report clicks."""

import html
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QIntValidator, QResizeEvent
from PySide6.QtWidgets import (
    QBoxLayout,
    QCheckBox,
    QGridLayout,
    QHBoxLayout,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from ..doctor import CheckResult
from ..i18n import t
from ..runner import Severity
from . import icons, theme
from .library import LibraryCard
from .logs import LogCard
from .playback import PlaybackPanel
from .widgets import (
    Card,
    LookPicker,
    Page,
    ResultLabel,
    ResultState,
    StatusDot,
    button,
    label,
    restyle,
)


def _check_mark(status: str) -> tuple[str, str]:
    """The sign and color of a check's result, in the colors in use now."""
    marks = {"ok": ("✓", theme.GREEN), "warn": ("!", theme.AMBER), "fail": ("✕", theme.RED)}
    return marks[status]


def add_steps(card: Card, steps: tuple[str, ...]) -> None:
    """Numbered instructions, set closer together than the other things on a card."""
    column = QVBoxLayout()
    column.setSpacing(6)
    for step in steps:
        column.addWidget(label(step, role="step"))
    card.body.addLayout(column)


class CheckCard(Card):
    """The self-check under the bot's status: one row per thing the bot needs."""

    run_requested = Signal()

    def __init__(self) -> None:
        super().__init__(t("Check that everything works"))
        card = self
        card.body.addWidget(
            label(
                t(
                    "The program checks the token and everything needed for music, then "
                    "really finds a track on YouTube and reads its audio. This takes about "
                    "half a minute."
                ),
                role="muted",
            )
        )
        self.rows = QVBoxLayout()
        self.rows.setSpacing(10)
        card.body.addLayout(self.rows)
        self.summary = ResultLabel()
        card.body.addWidget(self.summary)
        row = QHBoxLayout()
        self.run = button(t("Check again"))
        self.run.clicked.connect(self.run_requested)
        row.addWidget(self.run)
        row.addStretch(1)
        close = button(t("Hide"), kind="link")
        close.clicked.connect(self.hide)
        row.addWidget(close)
        card.body.addLayout(row)
        self.hide()  # shown when a check starts

    def start(self) -> None:
        while (item := self.rows.takeAt(0)) is not None:
            if (widget := item.widget()) is not None:
                widget.deleteLater()
        self.show()
        self.run.setEnabled(False)
        self.summary.show_result("busy", t("Checking…"))

    def add_result(self, result: CheckResult) -> None:
        mark, color = _check_mark(result.status)
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        icon = label(mark, wrap=False)
        icon.setFixedWidth(18)
        icon.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        icon.setStyleSheet(f"color: {color}; font-weight: 700; font-size: 11pt;")
        layout.addWidget(icon, alignment=Qt.AlignmentFlag.AlignTop)
        text = label(
            f"<b>{html.escape(result.name)}</b><br>"
            f'<span style="color:{theme.MUTED}">{html.escape(result.detail)}</span>'
        )
        text.setTextFormat(Qt.TextFormat.RichText)
        text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(text, stretch=1)
        self.rows.addWidget(row)

    def finish(self, state: ResultState, summary: str) -> None:
        self.run.setEnabled(True)
        self.summary.show_result(state, summary)

    def result_count(self) -> int:
        return self.rows.count()


# Narrower than this, the status bar puts its detail under the state.
BAR_NARROW = 820


def _upper(text: str) -> str:
    """Button and status words in capitals, in the skins that write them so."""
    return text.upper() if theme.decor("upper") else text


class LogPage(Page):
    """What the bot and the window did: the events card of the Bot page, on a page of its own."""

    def __init__(self, logs: LogCard) -> None:
        super().__init__("Log")
        self.logs = logs
        self.body.addWidget(logs, stretch=1)


class BotPage(Page):
    """Status, the start/stop button, the invite link and what is going on."""

    toggle_requested = Signal()
    take_over_requested = Signal()
    invite_requested = Signal()
    copy_invite_requested = Signal()
    open_logs_requested = Signal()
    check_requested = Signal()

    def __init__(self) -> None:
        super().__init__("Bot")

        # The player looks put the status in one bar: what the bot does, Check and the toggle.
        bar = theme.player_layout()
        status = Card()
        self.status_card = status
        if bar:
            self.title_label.hide()  # the bar says it all, as in a music app
            status.setObjectName("statusBar")
            status.body.setContentsMargins(18, 8, 18, 8)
            status.body.setSpacing(4)
        row = QHBoxLayout()
        row.setSpacing(14 if not bar else 10)
        self.dot = StatusDot(12 if bar else 16)
        row.addWidget(
            self.dot, alignment=Qt.AlignmentFlag.AlignVCenter if bar else Qt.AlignmentFlag.AlignTop
        )
        # Some skins name the state in a word of their own before it ("ON AIR").
        skin = theme.current_skin()
        self._tags = skin.status_tags if bar and skin is not None else None
        self.status_tag = label("", role="statusTag", wrap=False)
        self.status_tag.setVisible(self._tags is not None)
        row.addWidget(self.status_tag)
        direction = QBoxLayout.Direction
        texts = QBoxLayout(direction.LeftToRight if bar else direction.TopToBottom)
        texts.setSpacing(10 if bar else 4)
        self._bar = bar
        self._status_texts = texts
        self._bar_narrow = False
        self.status_title = label(role="statusTitle", wrap=not bar)
        # Wrapped in the bar too: in a narrow window the line goes on in a second one.
        self.status_detail = label(role="statusDetail" if bar else "muted")
        texts.addWidget(self.status_title)
        texts.addWidget(self.status_detail, stretch=1)
        row.addLayout(texts, stretch=1)
        self.run_check = button(
            t("Check") if bar else t("Check that everything works"), kind="plain" if bar else "link"
        )
        self.run_check.setToolTip(
            t("Checks the token and everything needed for music, about half a minute")
        )
        self.run_check.clicked.connect(self.check_requested)
        if bar:
            self.run_check.setText(_upper(t("Check")))
            self.run_check.setIcon(icons.icon("check", theme.color("checkIcon", theme.TEXT), 14))
            self.run_check.setMinimumHeight(42)
            self.run_check.setMinimumWidth(130)
        buttons_column = QVBoxLayout()
        buttons_column.setSpacing(8)
        self.toggle = button(t("Start bot"), kind="primary")
        self.toggle.setObjectName("botToggle")
        self.toggle.setMinimumWidth(170 if bar else 190)
        self.toggle.setMinimumHeight(42 if bar else 46)
        self.toggle.clicked.connect(self.toggle_requested)
        buttons_column.addWidget(self.toggle)
        self.take_over = button(t("Take over the bot"))
        self.take_over.setToolTip(t("Ask whoever hosts the bot now to hand it over to you"))
        self.take_over.clicked.connect(self.take_over_requested)
        self.take_over.hide()
        buttons_column.addWidget(self.take_over)
        status.body.addLayout(row)
        self.host_line = label(role="muted")
        self.host_line.hide()
        status.body.addWidget(self.host_line)
        if bar:
            # The state in a bar on the left, the two buttons beside it, as in the mockups.
            top = QHBoxLayout()
            top.setSpacing(12)
            top.addWidget(status, stretch=1)
            top.addSpacing(12)
            top.addWidget(self.run_check, alignment=Qt.AlignmentFlag.AlignVCenter)
            top.addLayout(buttons_column)
            self.body.addLayout(top)
        else:
            row.addLayout(buttons_column)
            check_row = QHBoxLayout()
            check_row.addWidget(self.run_check)
            check_row.addStretch(1)
            status.body.addLayout(check_row)
            self.body.addWidget(status)

        self.check = CheckCard()
        self.check.run_requested.connect(self.check_requested)
        self.body.addWidget(self.check)

        # Its folder is set by the window once the settings are read.
        self.playback = PlaybackPanel(
            Path("logs"), player=theme.player_layout(), wide=theme.wide_layout()
        )
        # In the player look the player takes the page's height (its queue and library reach
        # down to the card under it).
        self.body.addWidget(self.playback, stretch=1 if self.playback.player else 0)
        self.library = LibraryCard(self.playback, Path("logs"))
        self.playback.save_requested.connect(self.library.save_queue_now)
        if self.playback.player:
            self.playback.add_beside(self.library)  # beside the queue, under Add music
        else:
            self.body.addWidget(self.library)

        server = Card(t("How to use"))
        add_steps(
            server,
            (
                t("1. Invite the bot to your Discord server."),
                t("2. Join a voice channel and type /play and a track name or link in the chat."),
            ),
        )
        buttons = QHBoxLayout()
        self.invite = button(t("Invite to server"))
        self.invite.clicked.connect(self.invite_requested)
        self.copy_invite = button(t("Copy invite link"))
        self.copy_invite.clicked.connect(self.copy_invite_requested)
        buttons.addWidget(self.invite)
        buttons.addWidget(self.copy_invite)
        buttons.addStretch(1)
        server.body.addLayout(buttons)
        self.invite_result = ResultLabel()
        server.body.addWidget(self.invite_result)
        self.body.addWidget(server)

        # What goes on is on the Log page (see LogPage); the card is made here, so that the
        # events reach it from the first one.
        self.logs = LogCard()
        self.logs.open_folder_requested.connect(self.open_logs_requested)
        self.events = self.logs.view
        if not self.playback.player:
            self.body.addStretch(1)

    def replay(self, history: list[tuple[str, str, Severity]]) -> None:
        for stamp, text, severity in history:
            self.add_event(text, severity, stamp)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        if self._bar:
            # Narrow: the detail goes under the state, and Check keeps only its sign.
            narrow = event.size().width() < BAR_NARROW
            if narrow != self._bar_narrow:
                self._bar_narrow = narrow
                direction = QBoxLayout.Direction
                self._status_texts.setDirection(
                    direction.TopToBottom if narrow else direction.LeftToRight
                )
                self._status_texts.setSpacing(0 if narrow else 10)
                self.run_check.setText("" if narrow else _upper(t("Check")))
                self.run_check.setMinimumWidth(46 if narrow else 130)

    def set_status(self, color: str, title: str, detail: str) -> None:
        self.dot.set_color(color)
        self.status_title.setText(_upper(title))
        self.status_detail.setText(detail)
        if self._tags is not None:
            on_air = QColor(color) == QColor(theme.GREEN)
            self.status_tag.setText(self._tags[0] if on_air else self._tags[1])
            self.status_tag.setProperty("on", "true" if on_air else "")
            restyle(self.status_tag)

    def set_toggle(self, text: str, *, primary: bool, enabled: bool) -> None:
        self.toggle.setText(_upper(text))
        self.toggle.setEnabled(enabled)
        self.toggle.setProperty("kind", "primary" if primary else "plain")
        # A running bot's button stops it: some skins paint it red.
        self.toggle.setProperty("stop", "" if primary else "true")
        if theme.player_layout():
            self.toggle.setIcon(
                icons.icon(
                    "power",
                    theme.color("onAccent") if primary else theme.color("stopIcon", theme.TEXT),
                    15,
                )
            )
        restyle(self.toggle)
        # Never narrower than its words: "Stop bot" is longer in Russian than in English.
        self.toggle.setMinimumWidth(
            max(170 if theme.player_layout() else 190, self.toggle.sizeHint().width())
        )

    def set_host_line(self, text: str) -> None:
        self.host_line.setText(text)
        self.host_line.setVisible(bool(text))

    def set_invite_enabled(self, enabled: bool) -> None:
        self.invite.setEnabled(enabled)
        self.copy_invite.setEnabled(enabled)

    @property
    def history(self) -> list[tuple[str, str, Severity]]:
        return self.logs.history

    def add_event(self, text: str, severity: Severity = "info", stamp: str | None = None) -> None:
        self.logs.add_event(text, severity, stamp)


class NumberField(QLineEdit):
    """A short field for a whole number within limits."""

    def __init__(self, minimum: int, maximum: int) -> None:
        super().__init__()
        self._minimum = minimum
        self._maximum = maximum
        self.setValidator(QIntValidator(minimum, maximum, self))
        self.setFixedWidth(72)
        self.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.setToolTip(t("From {minimum} to {maximum}", minimum=minimum, maximum=maximum))

    def value(self) -> int:
        try:
            number = int(self.text())
        except ValueError:
            number = self._minimum
        return min(max(number, self._minimum), self._maximum)

    def set_value(self, value: int) -> None:
        self.setText(str(min(max(value, self._minimum), self._maximum)))


@dataclass(frozen=True)
class BehaviorValues:
    idle_minutes: int
    alone_seconds: int
    start_on_open: bool
    cookies_file: str
    host_name: str = ""
    leave_when_idle: bool = True
    leave_when_alone: bool = True
    media_keys: bool = True


class SettingsPage(Page):
    """The token and a few settings of the bot."""

    open_portal_requested = Signal()
    save_token_requested = Signal()
    save_behavior_requested = Signal()
    choose_cookies_requested = Signal()
    take_cookies_requested = Signal()
    delete_cookies_requested = Signal()

    def __init__(self) -> None:
        super().__init__("Settings")

        token = Card(t("Bot token"))
        token.body.addWidget(
            label(
                t(
                    "The token is the bot's password. Discord gives it for free, it takes a "
                    "couple of minutes."
                ),
                role="muted",
            )
        )
        add_steps(
            token,
            (
                t("1. Open the Discord developer site and sign in to your account."),
                t("2. Press New Application, enter the bot name and press Create."),
                t("3. Open the Bot page on the left, press Reset Token, then Copy."),
                t("4. Paste the token into the field below and press “Check and save”."),
            ),
        )
        portal_row = QHBoxLayout()
        portal = button(t("Open the Discord developer site"))
        portal.clicked.connect(self.open_portal_requested)
        portal_row.addWidget(portal)
        portal_row.addStretch(1)
        token.body.addLayout(portal_row)

        field_row = QHBoxLayout()
        self.token_field = QLineEdit()
        self.token_field.setEchoMode(QLineEdit.EchoMode.Password)
        self.token_field.setPlaceholderText(t("Paste the token here"))
        self.token_field.returnPressed.connect(self.save_token_requested)
        field_row.addWidget(self.token_field, stretch=1)
        paste = button(t("Paste"))
        paste.setToolTip(t("Paste the token from the clipboard"))
        paste.clicked.connect(self._paste_token)
        field_row.addWidget(paste)
        self.show_token = button(t("Show"))
        self.show_token.setCheckable(True)
        self.show_token.toggled.connect(self._toggle_token_visibility)
        field_row.addWidget(self.show_token)
        token.body.addLayout(field_row)

        save_row = QHBoxLayout()
        self.save_token = button(t("Check and save"), kind="primary")
        self.save_token.clicked.connect(self.save_token_requested)
        save_row.addWidget(self.save_token)
        save_row.addStretch(1)
        token.body.addLayout(save_row)
        self.token_result = ResultLabel()
        token.body.addWidget(self.token_result)
        self.body.addWidget(token)

        behavior = Card(t("Bot behavior"))
        name_row = QHBoxLayout()
        name_row.addWidget(
            label(t("Your name that others see while the bot runs on your computer:"))
        )
        self.host_name = QLineEdit()
        self.host_name.setMaxLength(32)
        self.host_name.setPlaceholderText(t("e.g. Anna"))
        self.host_name.setFixedWidth(200)
        name_row.addWidget(self.host_name)
        name_row.addStretch(1)
        behavior.body.addLayout(name_row)
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(12)
        grid.setColumnStretch(3, 1)
        # Each auto-leave has a box that turns it on; the time can be set only while it is on.
        self.leave_when_idle = QCheckBox(t("Leave the channel when the queue is empty after"))
        self.idle_minutes = NumberField(1, 180)
        idle_unit = label(t("min"), role="muted", wrap=False)
        self.leave_when_alone = QCheckBox(t("Leave when nobody is in the channel after"))
        self.alone_seconds = NumberField(5, 3600)
        alone_unit = label(t("sec"), role="muted", wrap=False)
        for row, (box, field, unit) in enumerate(
            (
                (self.leave_when_idle, self.idle_minutes, idle_unit),
                (self.leave_when_alone, self.alone_seconds, alone_unit),
            )
        ):
            box.setChecked(True)
            box.toggled.connect(field.setEnabled)
            box.toggled.connect(unit.setEnabled)
            grid.addWidget(box, row, 0)
            grid.addWidget(field, row, 1)
            grid.addWidget(unit, row, 2)
        behavior.body.addLayout(grid)

        self.start_on_open = QCheckBox(t("Start the bot as soon as the program opens"))
        behavior.body.addWidget(self.start_on_open)
        self.media_keys = QCheckBox(
            t("Media keys (play/pause, next, previous) control the music while it plays here")
        )
        self.media_keys.setChecked(True)
        self.media_keys.setToolTip(
            t("While the music plays here, other programs don't get these keys.")
        )
        behavior.body.addWidget(self.media_keys)

        behavior.body.addWidget(
            label(
                t(
                    "Your own YouTube cookies file, if you don't take the cookies from Firefox "
                    "below."
                ),
                role="muted",
            )
        )
        cookies_row = QHBoxLayout()
        self.cookies_file = QLineEdit()
        self.cookies_file.setPlaceholderText(t("Not selected"))
        cookies_row.addWidget(self.cookies_file, stretch=1)
        choose = button(t("Choose…"))
        choose.clicked.connect(self.choose_cookies_requested)
        cookies_row.addWidget(choose)
        behavior.body.addLayout(cookies_row)

        behavior_save_row = QHBoxLayout()
        save_behavior = button(t("Save"), kind="primary")
        save_behavior.clicked.connect(self.save_behavior_requested)
        behavior_save_row.addWidget(save_behavior)
        behavior_save_row.addStretch(1)
        behavior.body.addLayout(behavior_save_row)
        self.behavior_result = ResultLabel()
        behavior.body.addWidget(self.behavior_result)
        self.body.addWidget(behavior)
        self.body.addWidget(self._cookies_card())
        look = Card(t("Appearance"))
        look.body.addWidget(
            label(
                t("A whole skin, or dark or light and the color of buttons and highlights."),
                role="muted",
            )
        )
        self.look = LookPicker()
        look.body.addWidget(self.look)
        self.body.addWidget(look)
        self.body.addStretch(1)

    def _cookies_card(self) -> Card:
        card = Card(t("YouTube cookies"))
        card.body.addWidget(
            label(
                t(
                    "Needed only if YouTube asks the bot to sign in. Sign in to YouTube in "
                    "Firefox, better with a spare account, then press the button."
                ),
                role="muted",
            )
        )
        self.cookies_status = label("")
        card.body.addWidget(self.cookies_status)
        row = QHBoxLayout()
        self.take_cookies = button(t("Take cookies from Firefox"), kind="primary")
        self.take_cookies.clicked.connect(self.take_cookies_requested)
        row.addWidget(self.take_cookies)
        self.delete_cookies = button(t("Delete cookies"))
        self.delete_cookies.clicked.connect(self.delete_cookies_requested)
        row.addWidget(self.delete_cookies)
        row.addStretch(1)
        card.body.addLayout(row)
        self.cookies_result = ResultLabel()
        card.body.addWidget(self.cookies_result)
        card.body.addWidget(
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
        card.body.addWidget(
            label(
                t(
                    "Only Firefox works: Chrome and Edge don't let other programs read their "
                    "cookies on Windows."
                ),
                role="muted",
            )
        )
        return card

    def show_saved_cookies(self, status: str, *, can_take: bool, saved: bool) -> None:
        """What is saved now, and which of the two buttons can be pressed."""
        self.cookies_status.setText(status)
        self.take_cookies.setEnabled(can_take)
        self.delete_cookies.setEnabled(saved)

    def _paste_token(self) -> None:
        self.token_field.clear()
        self.token_field.paste()

    def _toggle_token_visibility(self, visible: bool) -> None:
        mode = QLineEdit.EchoMode.Normal if visible else QLineEdit.EchoMode.Password
        self.token_field.setEchoMode(mode)
        self.show_token.setText(t("Hide") if visible else t("Show"))

    def set_token_busy(self, busy: bool) -> None:
        self.save_token.setEnabled(not busy)
        self.token_field.setEnabled(not busy)

    def behavior(self) -> BehaviorValues:
        return BehaviorValues(
            idle_minutes=self.idle_minutes.value(),
            alone_seconds=self.alone_seconds.value(),
            start_on_open=self.start_on_open.isChecked(),
            cookies_file=self.cookies_file.text().strip(),
            host_name=self.host_name.text().strip(),
            leave_when_idle=self.leave_when_idle.isChecked(),
            leave_when_alone=self.leave_when_alone.isChecked(),
            media_keys=self.media_keys.isChecked(),
        )

    def set_behavior(self, values: BehaviorValues) -> None:
        self.idle_minutes.set_value(values.idle_minutes)
        self.alone_seconds.set_value(values.alone_seconds)
        self.start_on_open.setChecked(values.start_on_open)
        self.cookies_file.setText(values.cookies_file)
        self.host_name.setText(values.host_name)
        self.leave_when_idle.setChecked(values.leave_when_idle)
        self.leave_when_alone.setChecked(values.leave_when_alone)
        self.media_keys.setChecked(values.media_keys)
        # setChecked does not signal when the box keeps its state: sync the fields anyway.
        self.idle_minutes.setEnabled(values.leave_when_idle)
        self.alone_seconds.setEnabled(values.leave_when_alone)


class TransferPage(Page):
    """Packing the bot for another computer and the desktop shortcut."""

    pack_requested = Signal()
    shortcut_requested = Signal()
    reveal_archive_requested = Signal()
    client_exe_requested = Signal()
    reveal_client_exe_requested = Signal()

    def __init__(self) -> None:
        super().__init__("Transfer")

        pack = Card(t("Move the bot to another computer"))
        add_steps(
            pack,
            (
                t("1. Create an archive with the button below and move it to the other computer."),
                t("2. Unpack the archive there into any folder."),
                t(
                    "3. Run MusicBot.exe. It downloads everything it needs by itself, only "
                    "the internet is required."
                ),
            ),
        )
        self.include_token = QCheckBox(
            t("Put the token into the archive so you don't have to enter it again")
        )
        pack.body.addWidget(self.include_token)
        pack.body.addWidget(
            label(
                t(
                    "Don't show the archive with the token to anyone. And don't run the bot "
                    "on two computers at once: it will answer every command twice."
                ),
                role="muted",
            )
        )
        row = QHBoxLayout()
        self.pack = button(t("Create archive…"), kind="primary")
        self.pack.clicked.connect(self.pack_requested)
        row.addWidget(self.pack)
        self.reveal = button(t("Show archive in folder"))
        self.reveal.clicked.connect(self.reveal_archive_requested)
        self.reveal.hide()
        row.addWidget(self.reveal)
        row.addStretch(1)
        pack.body.addLayout(row)
        self.pack_result = ResultLabel()
        pack.body.addWidget(self.pack_result)
        self.body.addWidget(pack)

        shortcut = Card(t("Desktop shortcut"))
        shortcut.body.addWidget(
            label(t("To start Music Bot from the desktop with one click."), role="muted")
        )
        shortcut_row = QHBoxLayout()
        self.shortcut = button(t("Create shortcut"))
        self.shortcut.clicked.connect(self.shortcut_requested)
        shortcut_row.addWidget(self.shortcut)
        shortcut_row.addStretch(1)
        shortcut.body.addLayout(shortcut_row)
        self.shortcut_result = ResultLabel()
        shortcut.body.addWidget(self.shortcut_result)
        self.body.addWidget(shortcut)
        self.body.addStretch(1)

    def show_archive(self, path: Path | None) -> None:
        self.reveal.setVisible(path is not None)


@dataclass(frozen=True)
class BuildValues:
    """Everything the Client exe page sets.

    A new build option goes here, as a field on BuildPage, into .env in
    MainWindow._save_build_values and, if the exe has to carry it, into client_exe.Payload.
    """

    repo: str = ""
    branch: str = "main"
    gift: str = ""  # the gift button's track for the Ukrainian interface; empty: no gift
    gift_on: bool = True  # False: the track stays saved, but no gift in the file or the window


class BuildPage(Page):
    """Building MusicBot.exe with the token inside that downloads the code from GitHub."""

    build_requested = Signal()
    reveal_requested = Signal()
    gift_switched = Signal(bool)  # the "Include the gift" box, ticked or unticked by hand

    def __init__(self) -> None:
        super().__init__("Client exe")

        # The program that shows this page is a MusicBot.exe too, so say how the two differ.
        compare = Card(t("Two kinds of MusicBot.exe"))
        columns = QHBoxLayout()
        columns.setSpacing(24)
        for title, text in (
            (
                t("Yours (this window)"),
                t(
                    "Runs the bot from this project folder. Has every page: token, settings, "
                    "checks, building. Only you need it."
                ),
            ),
            (
                t("Client (built on this page)"),
                t(
                    "One file for the other people on the server. The token is inside, it "
                    "downloads the code from GitHub and updates it by itself. Its window has "
                    "only “Start music” and playback, no settings."
                ),
            ),
        ):
            column = QVBoxLayout()
            column.setSpacing(6)
            column.addWidget(label(title, role="subtitle"))
            column.addWidget(label(text, role="muted"))
            column.addStretch(1)
            columns.addLayout(column, stretch=1)
        compare.body.addLayout(columns)
        compare.body.addWidget(
            label(
                t(
                    "Either one can host the bot, one computer at a time: the windows show who "
                    "is hosting now."
                ),
                role="muted",
            )
        )
        self.body.addWidget(compare)

        about = Card(t("Before building"))
        self.checks = QVBoxLayout()
        self.checks.setSpacing(8)
        about.body.addLayout(self.checks)
        self.body.addWidget(about)

        source = Card(t("Where to download the code from"))
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(10)
        grid.setColumnStretch(1, 1)
        self.repo = QLineEdit()
        self.repo.setPlaceholderText(t("owner/name, for example user/music-bot"))
        grid.addWidget(label(t("GitHub repository"), wrap=False), 0, 0)
        grid.addWidget(self.repo, 0, 1)
        self.branch = QLineEdit()
        self.branch.setPlaceholderText("main")
        self.branch.setFixedWidth(160)
        grid.addWidget(label(t("Branch"), wrap=False), 1, 0)
        grid.addWidget(self.branch, 1, 1, alignment=Qt.AlignmentFlag.AlignLeft)
        source.body.addLayout(grid)
        source.body.addWidget(
            label(
                t(
                    "The repository must be public, with pyproject.toml in its root. These "
                    "settings are stored only in the .env file on this computer."
                ),
                role="muted",
            )
        )
        self.body.addWidget(source)

        gift = Card(t("Gift for the Ukrainian interface"))
        self.gift_on = QCheckBox(t("Include the gift: in the client file and in this window"))
        self.gift_on.setChecked(True)
        self.gift_on.clicked.connect(self.gift_switched)
        gift.body.addWidget(self.gift_on)
        gift_row = QHBoxLayout()
        gift_row.setSpacing(12)
        gift_row.addWidget(label(t("Track"), wrap=False))
        self.gift = QLineEdit()
        self.gift.setPlaceholderText(t("Link to a track or playlist, or a song name"))
        self.gift.setClearButtonEnabled(True)
        gift_row.addWidget(self.gift, stretch=1)
        gift.body.addLayout(gift_row)
        gift.body.addWidget(
            label(
                t(
                    "When the window is in Ukrainian, a gift box shows in it; pressing it adds "
                    "this track to the queue. It goes into the client file and works in this "
                    "window too. Untick the box to build without the gift and keep the track "
                    "for later. The track is saved when the file is built."
                ),
                role="muted",
            )
        )
        self.body.addWidget(gift)

        build = Card(t("Client file"))
        self.output = label(role="muted")
        self.output.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        build.body.addWidget(self.output)
        build.body.addWidget(
            label(
                t(
                    "This file contains the bot token. Give it only to people you trust and "
                    "don't post it online, including on GitHub."
                ),
                role="muted",
            )
        )
        row = QHBoxLayout()
        self.build = button(t("Build client exe"), kind="primary")
        self.build.clicked.connect(self.build_requested)
        row.addWidget(self.build)
        self.reveal = button(t("Show in folder"))
        self.reveal.clicked.connect(self.reveal_requested)
        self.reveal.hide()
        row.addWidget(self.reveal)
        row.addStretch(1)
        build.body.addLayout(row)
        self.result = ResultLabel()
        build.body.addWidget(self.result)
        self.body.addWidget(build)
        self.body.addStretch(1)

    def values(self) -> BuildValues:
        return BuildValues(
            repo=self.repo.text().strip(),
            branch=self.branch.text().strip() or "main",
            gift=self.gift.text().strip(),
            gift_on=self.gift_on.isChecked(),
        )

    def set_values(self, values: BuildValues) -> None:
        self.repo.setText(values.repo)
        self.branch.setText(values.branch)
        self.gift.setText(values.gift)
        self.gift_on.setChecked(values.gift_on)

    def set_output(self, path: Path) -> None:
        self.output.setText(t("The file will be saved here: {path}", path=path))

    def set_checks(self, checks: list[tuple[bool, str]]) -> None:
        """What has to be in place before building: (ready, text) for each thing."""
        while (item := self.checks.takeAt(0)) is not None:
            if (widget := item.widget()) is not None:
                widget.deleteLater()
        for ready, text in checks:
            mark, color = _check_mark("ok" if ready else "fail")
            line = label(
                f'<span style="color:{color}; font-weight:700">{mark}</span>&nbsp;&nbsp;'
                f"{html.escape(text)}"
            )
            line.setTextFormat(Qt.TextFormat.RichText)
            self.checks.addWidget(line)
