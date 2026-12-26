"""The simple client window: one big button, who hosts the bot, and nothing to set up.

It opens when the program was installed by the client MusicBot.exe (SIMPLE_MODE=true in
.env): the token is already there, so the only thing a person may want to change is the name
the others see.
"""

import contextlib
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

from PySide6.QtCore import QDateTime, QObject, Qt, QTimer, Signal
from PySide6.QtGui import (
    QAction,
    QCloseEvent,
    QDragEnterEvent,
    QDragMoveEvent,
    QDropEvent,
    QGuiApplication,
)
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QMainWindow,
    QMenu,
    QMessageBox,
    QScrollArea,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
    QWidgetAction,
)

from ..core import i18n, version
from ..core.config import ConfigError, Settings, load_settings
from ..core.envfile import update_env_file
from ..core.i18n import t
from ..host import desktop, youtube_cookies
from ..host.control import (
    EXIT_ALREADY_RUNNING,
    EXIT_CONFIG_ERROR,
    EXIT_LOGIN_FAILED,
    EXIT_OK,
    Control,
)
from ..host.hosting import View, clean_name
from ..host.runner import BotRunner, Event, Finished, LogLine, Online, Phase, PhaseChanged
from . import looks, theme
from .cookies import CookiesDialog, cookies_failed_text, saved_cookies_state
from .experimental import switch as experiment
from .experimental.switch import ExperimentBox
from .gift import GiftButton
from .hosting import CoordinatorFactory, HostingWatch, describe, discord_coordinator, saved_session
from .library import LibraryCard
from .media import MediaControls
from .playback import PlaybackPanel, link_in
from .update import UpdateChecker
from .widgets import (
    Card,
    LanguageSwitch,
    LookPicker,
    ResultState,
    StatusDot,
    WindowFit,
    brand_plate,
    button,
    label,
    restyle,
)

START_TEXT = "Start music"
STOP_TEXT = "Stop music"

NameAsker = Callable[[QWidget, str], str | None]


def ask_name_dialog(parent: QWidget, current: str) -> str | None:
    text, ok = QInputDialog.getText(
        parent,
        desktop.APP_NAME,
        t("What's your name? Others will see it while the music plays through your computer."),
        text=current,
    )
    return text if ok else None


# How often the window asks GitHub for a new version.
UPDATE_CHECK_MS = 30 * 60 * 1000


class _Bridge(QObject):
    runner_event = Signal(object)
    call = Signal(object)  # a function to run on the window's thread, sent from another one


class ClientWindow(QMainWindow):
    def __init__(
        self,
        root_dir: Path,
        *,
        first_run_prompts: bool = True,
        hosting: CoordinatorFactory | None = discord_coordinator,
        ask_name: NameAsker = ask_name_dialog,
    ) -> None:
        super().__init__()
        self.root_dir = root_dir
        self.settings: Settings | None = None
        self.config_error: str | None = None
        self._ask_name = ask_name
        self._hosting_factory = hosting
        self._session: str | None = None  # read from the runtime folder when needed
        self.hosting: HostingWatch | None = None
        self._hosting_key: tuple[object, ...] | None = None
        self._handover_to: str | None = None
        self._showing_other_host = False  # the status says where the music plays now
        self._waiting_for_host = False
        self._last_error = ""
        self._quitting = False
        self._tray_hint_shown = False
        # The last "starting / online / stopping" event: shown again after a language switch.
        self._last_state: Event | None = None
        self.media: MediaControls | None = None
        self._look_menu: QMenu | None = None
        # The update: the newest commit GitHub named, what the last check said, and the
        # MusicBot.exe to start once the window has closed (read by run_gui).
        self._latest_commit: str | None = None
        # Kept as a function so that a language switch shows it in the new language.
        self._update_note: Callable[[], str] | None = None
        self.restart_with: Path | None = None
        self._updates = UpdateChecker(self)
        self._updates.finished.connect(self._on_update_checked)

        self._bridge = _Bridge()
        self._bridge.runner_event.connect(self._on_runner_event)
        self._bridge.call.connect(lambda function: function())
        self.cookies_dialog: CookiesDialog | None = None
        self._taking_cookies = False
        self.runner = BotRunner(root_dir, self._bridge.runner_event.emit)

        self.setWindowTitle(desktop.APP_NAME)
        with contextlib.suppress(ConfigError):
            loaded = load_settings()
            i18n.set_language(loaded.language)
            theme.apply(theme.ASSETS, loaded.theme, loaded.accent, loaded.skin)
            theme.set_layout(loaded.layout)
            theme.set_animation(loaded.animation)
            experiment.set_enabled(loaded.experimental)
            experiment.set_favorite(loaded.experiment_favorite)
        # Each layout has its own usual, smallest and largest window size.
        self._fit = WindowFit(self, "client", lambda: getattr(self, "_scroll", None))
        self.setAcceptDrops(True)  # a link dragged from a browser goes into the queue
        self._fit.apply(resize=True)
        self._build()
        QGuiApplication.styleHints().colorSchemeChanged.connect(self._system_look_changed)
        experiment.state.favorite_changed.connect(self._save_favorite)
        self.media = MediaControls(lambda: self.playback, lambda: int(self.winId()))
        self._tray = self._build_tray()
        self._reload_settings()
        self._show_idle_status()

        self._requests = QTimer(self)
        self._requests.timeout.connect(self._check_requests)
        self._requests.start(400)

        if first_run_prompts and self.settings is not None and self.settings.host_name is None:
            QTimer.singleShot(500, self._ask_name_first_time)

        # GitHub is asked now and then, so a window that stays open in the tray still learns
        # about a new version.
        self._update_timer = QTimer(self)
        self._update_timer.timeout.connect(self.check_for_update)
        self._update_timer.start(UPDATE_CHECK_MS)
        QTimer.singleShot(3000, self.check_for_update)

    # ----- layout -----

    def _build(self) -> None:
        root = QWidget()
        root.setObjectName("root")
        layout = QVBoxLayout(root)
        layout.setContentsMargins(24, 22, 24, 18)
        layout.setSpacing(16)

        brand = QHBoxLayout()
        brand.setSpacing(10)
        # The same name plate as in the main window (a metal plate on the Hi-Fi deck).
        brand.addWidget(brand_plate(QApplication.windowIcon()))
        brand.addStretch(1)
        # In Ukrainian, a gift box adds the track sewn into the client exe.
        self.gift = GiftButton(size=44)
        self.gift.clicked.connect(lambda: self.gift.open(self.playback))
        brand.addWidget(self.gift)
        self.language_switch = LanguageSwitch()
        self.language_switch.setToolTip("Language / Мова / Язык")
        self.language_switch.changed.connect(self.set_language)
        brand.addWidget(self.language_switch)
        layout.addLayout(brand)

        # The cards scroll; the name, the language switch and the footer stay in place.
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        content = QWidget()
        content.setObjectName("page")
        cards = QVBoxLayout(content)
        cards.setContentsMargins(0, 0, 4, 0)
        cards.setSpacing(16)
        scroll.setWidget(content)
        layout.addWidget(scroll, stretch=1)
        self._scroll = scroll

        # The status on the left and the one big button on the right, as in the mockups.
        card = Card()
        row = QHBoxLayout()
        row.setSpacing(14)
        self.dot = StatusDot()
        row.addWidget(self.dot, alignment=Qt.AlignmentFlag.AlignVCenter)
        texts = QVBoxLayout()
        texts.setSpacing(2)
        self.status_title = label(role="statusTitle")
        self.status_detail = label(role="muted")
        texts.addWidget(self.status_title)
        texts.addWidget(self.status_detail)
        row.addLayout(texts, stretch=1)
        self.toggle = button(t(START_TEXT), kind="primary")
        self.toggle.setProperty("toggle", "true")
        self.toggle.setMinimumHeight(48)
        self.toggle.clicked.connect(self.toggle_bot)
        row.addWidget(self.toggle, alignment=Qt.AlignmentFlag.AlignVCenter)
        card.body.addLayout(row)
        self.take_over = button(t("Take over the bot"))
        self.take_over.setMinimumHeight(40)
        self.take_over.setToolTip(t("The music will stop there and start here"))
        self.take_over.clicked.connect(self.take_over_bot)
        self.take_over.hide()
        card.body.addWidget(self.take_over)
        self.host_line = label(role="muted")
        card.body.addWidget(self.host_line)
        self.host_line.hide()  # shown when it has something to say
        cards.addWidget(card)
        self._status_card = card

        self.playback = PlaybackPanel(
            self.root_dir / self._log_dir,
            player=theme.player_layout(),
            wide=theme.wide_layout(),
        )
        # In the player look the player takes the window's height (its queue and library
        # reach down to the cards under it), as in the mockups.
        cards.addWidget(self.playback, stretch=1 if self.playback.player else 0)
        self.playback.changed.connect(self._refresh_media)
        self.library = LibraryCard(self.playback, self.root_dir / self._log_dir)
        self.playback.save_requested.connect(self.library.save_queue_now)
        if self.playback.player:
            self.playback.add_beside(self.library)
        else:
            cards.addWidget(self.library)

        help_card = Card(t("How to listen"))
        steps = QVBoxLayout()
        steps.setSpacing(6)
        for step in (
            t("1. If nobody is hosting the music yet, press “Start music”."),
            t("2. Join a voice channel on the server."),
            t("3. Type /play and a song name or link in the chat."),
            t("Other commands (/skip, /queue, /stop) show up when you type / in the chat."),
        ):
            steps.addWidget(label(step, role="step"))
        help_card.body.addLayout(steps)
        # YouTube may want a signed-in account (18+ videos, "not a bot"): the cookies from
        # Firefox are taken here, as on the main window's Settings page.
        steps.addWidget(label(t("If YouTube skips a track and asks to sign in:"), role="step"))
        self.cookies_link = button(t("YouTube cookies"), kind="link")
        self.cookies_link.clicked.connect(self.open_cookies)
        help_card.body.addWidget(self.cookies_link, alignment=Qt.AlignmentFlag.AlignLeft)
        help_card.body.addStretch(1)

        version_card = Card(t("Program version"))
        self.version_line = label(role="muted")
        version_card.body.addWidget(self.version_line)
        self.update_line = label(role="muted")
        version_card.body.addWidget(self.update_line)
        self.update_button = button(t("Update and restart"), kind="primary")
        self.update_button.setMinimumHeight(40)
        self.update_button.clicked.connect(self.update_and_restart)
        version_card.body.addWidget(self.update_button)
        self.check_update_button = button(t("Check for updates"), kind="link")
        self.check_update_button.clicked.connect(self.check_for_update)
        version_card.body.addWidget(self.check_update_button, alignment=Qt.AlignmentFlag.AlignLeft)
        version_card.body.addStretch(1)
        self._help_card, self._version_card = help_card, version_card
        if self.playback.wide:
            # Side by side under the wide player; one under the other in a narrow window.
            bottom = QHBoxLayout()
            bottom.setSpacing(16)
            bottom.addWidget(help_card, stretch=3)
            bottom.addWidget(version_card, stretch=2)
            cards.addLayout(bottom)
        else:
            cards.addWidget(help_card)
            cards.addWidget(version_card)
        # The experimental version (absurd controls, see experimental/): at the bottom of the page.
        self.experiment_box = ExperimentBox()
        self.experiment_box.toggled.connect(self.set_experimental)
        self.experiment_box.lab_requested.connect(lambda: self.playback.experiment.open_lab())
        cards.addWidget(self.experiment_box)
        if not self.playback.wide:
            cards.addStretch(1)
        self._show_version()

        footer = QHBoxLayout()
        self.name_label = label(role="footerName", wrap=False)
        footer.addWidget(self.name_label, stretch=1)
        rename = button(t("Change name"), kind="link")
        rename.clicked.connect(self.change_name)
        footer.addWidget(rename)
        self.look_button = button(t("Appearance"), kind="link")
        self.look_button.clicked.connect(self._show_look_menu)
        footer.addWidget(self.look_button)
        logs = button(t("Logs"), kind="link")
        logs.clicked.connect(lambda: desktop.open_folder(self.root_dir / self._log_dir))
        footer.addWidget(logs)
        leave = button(t("Quit"), kind="link")
        leave.clicked.connect(self.quit_app)
        footer.addWidget(leave)
        layout.addLayout(footer)
        self.setCentralWidget(root)
        if self.playback.player and looks.current() is not None:
            # The skin's look draws the window as its mockup: everything gets its place there.
            from .looks import tune as look_tune

            self.playback.library_card = self.library
            look_tune.client(self)
        elif looks.current() is not None:
            from .looks import tune as look_tune

            look_tune.classic(self)

    def _build_tray(self) -> QSystemTrayIcon | None:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return None
        tray = QSystemTrayIcon(QApplication.windowIcon(), self)
        tray.setToolTip(desktop.APP_NAME)
        menu = QMenu()
        self._tray_show = QAction(t("Open Music Bot"), menu)
        self._tray_show.triggered.connect(self.show_window)
        self._tray_toggle = QAction(t(START_TEXT), menu)
        self._tray_toggle.triggered.connect(self.toggle_bot)
        self._tray_leave = QAction(t("Quit the program"), menu)
        self._tray_leave.triggered.connect(self.quit_app)
        menu.addAction(self._tray_show)
        menu.addAction(self._tray_toggle)
        menu.addSeparator()
        menu.addAction(self._tray_leave)
        if self.media is not None:
            self.media.add_to(menu)
        tray.setContextMenu(menu)
        self._tray_menu = menu
        tray.activated.connect(self._on_tray_activated)
        tray.show()
        return tray

    # ----- language -----

    def set_language(self, code: str) -> None:
        """Switch the interface language now and remember it in .env."""
        code = i18n.set_language(code)
        update_env_file(
            self.root_dir / ".env", {"LANGUAGE": code}, example_path=self.root_dir / ".env.example"
        )
        self._rebuild()

    # ----- YouTube cookies -----

    @property
    def _saved_cookies_path(self) -> Path:
        return self.root_dir / youtube_cookies.SAVED_COOKIES_FILE

    def open_cookies(self) -> None:
        if self.cookies_dialog is None:
            dialog = CookiesDialog(self)
            dialog.box.take_requested.connect(self.take_cookies)
            dialog.box.delete_requested.connect(self.delete_cookies)
            self.cookies_dialog = dialog
        self._refresh_cookies()
        self.cookies_dialog.show()
        self.cookies_dialog.raise_()
        self.cookies_dialog.activateWindow()

    def _refresh_cookies(self) -> None:
        if self.cookies_dialog is None:
            return
        chosen = self.settings.cookies_file if self.settings is not None else None
        status, can_take, saved = saved_cookies_state(self._saved_cookies_path, chosen)
        if self._taking_cookies:
            can_take = saved = False
        self.cookies_dialog.box.show_saved(status, can_take=can_take, saved=saved)

    def _cookies_result(self, state: ResultState, text: str) -> None:
        if self.cookies_dialog is not None:
            self.cookies_dialog.box.result.show_result(state, text)

    def take_cookies(self) -> None:
        """Read YouTube's cookies from Firefox in the background, then save them encrypted."""
        if self._taking_cookies:
            return
        self._taking_cookies = True
        self._refresh_cookies()
        self._cookies_result("busy", t("Reading the cookies from Firefox…"))
        path = self._saved_cookies_path

        def work() -> None:
            failed: Exception | None = None
            try:
                youtube_cookies.take_from_firefox(path)
            except Exception as error:  # shown to the person in the window, not raised
                failed = error
            self._bridge.call.emit(lambda: self._cookies_taken(failed))

        threading.Thread(target=work, name="take-cookies", daemon=True).start()

    def _cookies_taken(self, error: Exception | None) -> None:
        self._taking_cookies = False
        self._refresh_cookies()
        if error is not None:
            self._cookies_result("error", cookies_failed_text(error))
        elif self.runner.running:
            self._cookies_result(
                "ok", t("Saved and encrypted. The bot uses them after it restarts.")
            )
        else:
            self._cookies_result("ok", t("Saved and encrypted. The bot will use them."))

    def delete_cookies(self) -> None:
        try:
            youtube_cookies.delete(self._saved_cookies_path)
        except youtube_cookies.CookieError as error:
            self._cookies_result("error", str(error))
            return
        self._refresh_cookies()
        if self.runner.running:
            self._cookies_result(
                "ok", t("Deleted. The bot keeps them in memory until it restarts.")
            )
        else:
            self._cookies_result("ok", t("Deleted."))

    # ----- look -----

    def _show_look_menu(self) -> None:
        menu = QMenu(self)
        picker = LookPicker()
        picker.setContentsMargins(10, 8, 10, 8)
        picker.changed.connect(lambda mode, accent: (menu.close(), self.set_look(mode, accent)))
        picker.skin_changed.connect(lambda name: (menu.close(), self.set_skin(name)))
        picker.layout_changed.connect(lambda name: (menu.close(), self.set_layout(name)))
        picker.animation_changed.connect(lambda on: (menu.close(), self.set_animation(on)))
        action = QWidgetAction(menu)
        action.setDefaultWidget(picker)
        menu.addAction(action)
        self._look_menu = menu  # for tests; replaced each time
        menu.popup(self.look_button.mapToGlobal(self.look_button.rect().topLeft()))

    def set_look(self, mode: str, accent: str) -> None:
        """Switch to dark or light and an accent color now, and remember them in .env."""
        theme.apply(theme.ASSETS, mode, accent)
        update_env_file(
            self.root_dir / ".env",
            {"THEME": theme.mode, "ACCENT": theme.accent_name},
            example_path=self.root_dir / ".env.example",
        )
        self._redraw_look()

    def set_skin(self, name: str) -> None:
        """Switch to another skin now, and remember it in .env."""
        theme.apply(theme.ASSETS, skin=name)
        update_env_file(
            self.root_dir / ".env",
            {"SKIN": theme.skin_name},
            example_path=self.root_dir / ".env.example",
        )
        self._redraw_look()

    def set_layout(self, name: str) -> None:
        """Switch the playback part to the player or the classic card, and remember it in .env."""
        theme.set_layout(name)
        update_env_file(
            self.root_dir / ".env",
            {"LAYOUT": theme.layout},
            example_path=self.root_dir / ".env.example",
        )
        self._redraw_look()
        self._fit.apply(resize=True)

    def _save_favorite(self, name: str) -> None:
        """Remember the odd way marked with a star (the lab's main one) in .env."""
        update_env_file(
            self.root_dir / ".env",
            {"EXPERIMENT_FAVORITE": name or None},
            example_path=self.root_dir / ".env.example",
        )

    def set_experimental(self, on: bool) -> None:
        """Turn the experimental version on or off now, and remember it in .env."""
        experiment.set_enabled(on)
        update_env_file(
            self.root_dir / ".env",
            {"EXPERIMENTAL": "true" if on else None},
            example_path=self.root_dir / ".env.example",
        )

    def set_animation(self, on: bool) -> None:
        """Let the skin's picture move or keep it still, and remember it in .env."""
        theme.set_animation(on)
        update_env_file(
            self.root_dir / ".env",
            {"ANIMATION": None if on else "false"},
            example_path=self.root_dir / ".env.example",
        )
        self._redraw_look()

    def _system_look_changed(self) -> None:
        if theme.mode == "system":
            theme.apply(theme.ASSETS)
            self._redraw_look()

    def _redraw_look(self) -> None:
        desktop.use_dark_title_bar(int(self.winId()), theme.dark)
        self._rebuild()

    def _rebuild(self) -> None:
        """Build the window again (new language or colors), keeping what it shows."""
        if self.cookies_dialog is not None:  # opened again in the new language when needed
            self.cookies_dialog.close()
            self.cookies_dialog.deleteLater()
            self.cookies_dialog = None
        self._build()
        # Another language or skin may need a wider window (see fit_window).
        self._fit.apply(resize=False)
        if self._tray is not None:
            self._tray_show.setText(t("Open Music Bot"))
            self._tray_leave.setText(t("Quit the program"))
        self._reload_settings()
        if self.runner.running:
            self._set_toggle(t(STOP_TEXT), primary=False, enabled=True)
            if self._last_state is not None:
                self._on_runner_event(self._last_state)
            else:
                self._set_status(theme.AMBER, t("Starting the music…"))
        elif self._waiting_for_host:
            self._set_status(theme.AMBER, t("Checking…"))
            self._set_toggle(t("Waiting…"), primary=False, enabled=False)
        else:
            self._show_idle_status()
        if self.hosting is not None and self.hosting.view is not None:
            self._on_hosting_view(self.hosting.view)

    # ----- settings and hosting -----

    @property
    def _log_dir(self) -> Path:
        return self.settings.log_dir if self.settings is not None else Path("logs")

    @property
    def _ready(self) -> bool:
        return self.settings is not None and self.settings.discord_token is not None

    def _reload_settings(self) -> None:
        try:
            self.settings, self.config_error = load_settings(), None
        except ConfigError as error:
            self.settings, self.config_error = None, str(error)
        self.gift.set_track(
            self.settings.gift_track
            if self.settings is not None and self.settings.gift_enabled
            else None
        )
        name = self.settings.display_host_name if self.settings is not None else ""
        # Just the name, as in the mockups; the sentence is in the tooltip.
        self.name_label.setText(name or t("No name"))
        self.name_label.setToolTip(
            t("Others see you as: {name}", name=name)
            if name
            else t("No name set: others will see “no name”.")
        )
        self.playback.set_runtime_dir(self.root_dir / self._log_dir)
        self.library.set_folder(self.root_dir / self._log_dir)
        if self.media is not None and self.settings is not None:
            self.media.set_keys_wanted(self.settings.media_keys)
        self._update_hosting()
        self._update_playback()

    def _update_hosting(self) -> None:
        """(Re)create the hosting watch when the token, the name or the channel has changed."""
        # While the bot runs, or a claim or a takeover is under way, the watch is busy: replacing
        # it would lose the answer and leave the window waiting. It is checked again afterwards.
        if self.runner.running or self._waiting_for_host:
            return
        settings = self.settings
        token = settings.discord_token if settings is not None else None
        key = (
            (token.get_secret_value(), settings.display_host_name, settings.hosting_channel_id)
            if settings is not None and token is not None and self._hosting_factory is not None
            else None
        )
        if key == self._hosting_key and (self.hosting is not None or key is None):
            return
        self._hosting_key = key
        if self.hosting is not None:
            self.hosting.shutdown()
            self.hosting.deleteLater()
            self.hosting = None
        if self._hosting_factory is None or not self._ready:
            self._set_host_line("")
            return
        assert self.settings is not None
        if self._session is None:
            self._session = saved_session(self.root_dir / self.settings.log_dir)
        self.hosting = HostingWatch(self._hosting_factory(self.settings, self._session), self)
        self.hosting.view_changed.connect(self._on_hosting_view)
        self.hosting.takeover_requested.connect(self._on_takeover_requested)
        self._set_host_line(describe(None))
        self.hosting.refresh()

    def _save_name(self, name: str) -> None:
        update_env_file(self.root_dir / ".env", {"HOST_NAME": clean_name(name)})
        self._reload_settings()

    def _ask_name_first_time(self) -> None:
        answer = self._ask_name(self, "")
        if answer and answer.strip():
            self._save_name(answer.strip())

    def change_name(self) -> None:
        current = self.settings.display_host_name if self.settings is not None else ""
        answer = self._ask_name(self, current)
        if answer is None or not answer.strip():
            return
        self._save_name(answer.strip())
        if self.runner.running:
            self.status_detail.setText(
                t("The new name will show the next time the music is started.")
            )

    # ----- status -----

    def _set_status(self, color: str, title: str, detail: str = "") -> None:
        self._showing_other_host = False
        self.dot.set_color(color)
        self.status_title.setText(title)
        self.status_detail.setText(detail)

    def _set_host_line(self, text: str) -> None:
        self.host_line.setText(text)
        self.host_line.setVisible(bool(text))

    def _set_toggle(self, text: str, *, primary: bool, enabled: bool) -> None:
        self.toggle.setText(text)
        self.toggle.setEnabled(enabled)
        self.toggle.setProperty("kind", "primary" if primary else "plain")
        restyle(self.toggle)
        if self._tray is not None:
            self._tray_toggle.setText(text)
            self._tray_toggle.setEnabled(enabled)

    def _show_idle_status(self) -> None:
        if self.config_error is not None:
            self._set_status(
                theme.RED,
                t("Error in the settings"),
                t("Ask the person who gave you the program to send MusicBot.exe again."),
            )
            self._set_toggle(t(START_TEXT), primary=True, enabled=False)
        elif not self._ready:
            self._set_status(
                theme.RED,
                t("No bot token"),
                t("Ask the person who gave you the program to send MusicBot.exe again."),
            )
            self._set_toggle(t(START_TEXT), primary=True, enabled=False)
        else:
            self._set_status(theme.GRAY, t("Music is off"), "")
            self._set_toggle(t(START_TEXT), primary=True, enabled=True)

    def _on_hosting_view(self, view: View) -> None:
        self._set_host_line(describe(view))
        idle = not self.runner.running and not self._waiting_for_host
        self.take_over.setVisible(view.kind == "other" and idle)
        if idle and self._ready and self._handover_to is None:
            if view.kind == "other":
                self._set_status(
                    theme.GREEN,
                    t("Music is playing on {host}'s computer", host=view.host),
                    t("You can join the voice channel and type /play right away."),
                )
                self._showing_other_host = True
            elif self._showing_other_host:
                self._show_idle_status()  # that host has gone
        self._update_playback()

    def _update_playback(self) -> None:
        """The playback card works while the music runs through this computer."""
        hosting_here = self.runner.running and self._last_state is not None
        view = self.hosting.view if self.hosting is not None else None
        elsewhere = view is not None and view.kind == "other"
        if elsewhere:
            hint = t(
                "This works on the computer that plays the music. From here, use /play in Discord."
            )
        else:
            hint = t("Start the music to use this.")
        self.playback.set_hosting_here(hosting_here, hint, elsewhere=elsewhere)

    def _on_runner_event(self, event: Event) -> None:
        if isinstance(event, (PhaseChanged, Online)):
            self._last_state = event
        elif isinstance(event, Finished):
            self._last_state = None
        match event:
            case LogLine(text, severity):
                if severity == "error":
                    self._last_error = text
            case PhaseChanged(Phase.UPDATING):
                self._set_status(theme.AMBER, t("Starting the music…"), t("Checking for updates."))
            case PhaseChanged(Phase.CONNECTING):
                self._set_status(theme.AMBER, t("Starting the music…"), t("Connecting to Discord."))
            case PhaseChanged(Phase.WAITING, seconds):
                self._set_status(
                    theme.RED,
                    t("Failure, will retry soon"),
                    t(
                        "{value} Next attempt in {seconds} s.",
                        value=self._last_error or t("The bot stopped because of an error."),
                        seconds=seconds,
                    ),
                )
            case PhaseChanged(Phase.STOPPING):
                self._set_status(theme.AMBER, t("Stopping the music…"))
                self._set_toggle(t("Stopping…"), primary=False, enabled=False)
            case Online(_, guilds):
                detail = t("Join a voice channel and type /play and a song name in the chat.")
                if guilds == 0:
                    detail = t(
                        "The bot has not been added to any server yet. Ask the person who gave "
                        "you the program to invite it."
                    )
                self._set_status(theme.GREEN, t("Music is running through your computer"), detail)
                if self._tray is not None:
                    self._tray.setToolTip(t("{APP_NAME}: music is on", APP_NAME=desktop.APP_NAME))
            case Finished(exit_code):
                self._on_finished(exit_code)
        self._update_playback()

    def _on_finished(self, exit_code: int) -> None:
        if self._tray is not None:
            self._tray.setToolTip(desktop.APP_NAME)
        if self._quitting:
            if self.hosting is not None:
                self.hosting.release_now()
            QApplication.quit()
            return
        # The name, the token or the channel may have changed while the bot ran: the watch
        # could not be replaced then. Replace it now, once the release has gone through (doing
        # it sooner would cancel the release).
        wait = getattr(self.runner, "wait", None)
        if callable(wait):
            wait(1.0)  # Finished is its last word: let `running` turn false
        if self.hosting is not None:
            self.hosting.release(then=self._update_hosting)
        else:
            self._update_hosting()
        self._show_idle_status()
        if self._handover_to is not None:
            self._set_status(
                theme.GRAY,
                t("{handover_to} took over the bot", handover_to=self._handover_to),
                t("The music now plays through that person's computer."),
            )
            self._handover_to = None
        elif exit_code == EXIT_LOGIN_FAILED:
            self._set_status(
                theme.RED,
                t("Discord rejected the bot token"),
                t("Ask the person who gave you the program to send a new MusicBot.exe."),
            )
            self.show_window()
        elif exit_code == EXIT_ALREADY_RUNNING:
            self._set_status(
                theme.RED, t("Music is already on"), t("It is running in another window.")
            )
        elif exit_code not in (EXIT_OK, EXIT_CONFIG_ERROR):
            self._set_status(
                theme.RED,
                t("Music stopped because of an error"),
                self._last_error or t("See the logs."),
            )

    # ----- the bot -----

    def toggle_bot(self) -> None:
        if self.runner.running:
            self.stop_bot()
        else:
            self.start_bot()

    def start_bot(self) -> None:
        if self.runner.running or not self._ready or self._waiting_for_host:
            return
        self._last_error = ""
        self.take_over.hide()
        if self.hosting is None:
            self._on_claimed(View("me"))
            return
        self._set_status(
            theme.AMBER,
            t("Starting the music…"),
            t("Checking whether someone else has started it."),
        )
        self._set_toggle(t("Checking…"), primary=False, enabled=False)
        self._waiting_for_host = True
        self.hosting.claim(self._on_claimed)

    def take_over_bot(self) -> None:
        if self.runner.running or self.hosting is None or self._waiting_for_host:
            return
        host = self.hosting.view.host if self.hosting.view else None
        self.take_over.hide()
        self._set_status(
            theme.AMBER,
            t("Asking {value} to hand over the bot…", value=host or t("the host")),
            t("The music will stop there and start here. This usually takes up to half a minute."),
        )
        self._set_toggle(t("Waiting…"), primary=False, enabled=False)
        self._waiting_for_host = True
        self.hosting.take_over(self._on_claimed)

    def _on_claimed(self, view: View) -> None:
        self._waiting_for_host = False
        if self.runner.running or self.settings is None:
            return
        if view.kind == "other":
            host = view.host or t("someone else")
            self._set_status(
                theme.GREEN,
                t("Music is playing on {host}'s computer", host=host),
                t(
                    "No need to start it a second time: join the voice channel and type "
                    "/play. If you want the music to run through your computer, take over "
                    "the bot."
                ),
            )
            self._set_toggle(t(START_TEXT), primary=True, enabled=True)
            self.take_over.show()
            self._update_hosting()  # the name may have changed while it waited
            return
        self._set_status(theme.AMBER, t("Starting the music…"), "")
        self._set_toggle(t(STOP_TEXT), primary=False, enabled=True)
        self.runner.start(self.settings)

    def stop_bot(self) -> None:
        self.runner.stop()

    def _on_takeover_requested(self, name: str) -> None:
        if not self.runner.running:
            return
        self._handover_to = name
        self.runner.stop()

    # ----- window, tray, exit -----

    # ----- version and updates -----

    def _show_version(self) -> None:
        installed = version.installed(self.root_dir)
        self.version_line.setText(installed.describe())
        note = self._update_note() if self._update_note is not None else ""
        if not note and (problem := version.last_update_problem(self.root_dir / self._log_dir)):
            note = t("The last update did not go through: {value}", value=problem)
        self.update_line.setText(note)
        self.update_line.setVisible(bool(note))
        newer = self._latest_commit is not None and self._latest_commit != installed.commit
        self.update_button.setVisible(newer)
        self.check_update_button.setEnabled(not self._updates.busy)

    def check_for_update(self) -> None:
        settings = self.settings
        if settings is None or not settings.github_repo:
            return  # not installed by the client MusicBot.exe: nothing to compare with
        if self._updates.check(settings.github_repo, settings.github_branch):
            self.check_update_button.setEnabled(False)

    def _on_update_checked(self, latest: str | None, error: str | None) -> None:
        if error is not None or latest is None:
            reason = error or "?"
            self._update_note = lambda: t("Could not check for updates: {error}", error=reason)
        else:
            self._latest_commit = latest
            now = QDateTime.currentDateTime().toString("HH:mm")
            if latest == version.installed(self.root_dir).commit:
                self._update_note = lambda: t(
                    "This is the newest version (checked at {time}).", time=now
                )
            else:
                self._update_note = lambda: t(
                    "A new version is on GitHub: {value}. Press the button to install it.",
                    value=latest[:7],
                )
        self._show_version()

    def update_and_restart(self) -> None:
        launcher = version.remembered_launcher(self.root_dir / self._log_dir)
        if launcher is None:
            QMessageBox.information(
                self,
                desktop.APP_NAME,
                t(
                    "Close the program (Quit) and start MusicBot.exe again: it installs the "
                    "new version as it starts."
                ),
            )
            return
        if self.runner.running:
            answer = QMessageBox.question(
                self,
                desktop.APP_NAME,
                t(
                    "The music stops while the new version installs (about a minute) and "
                    "then has to be started again. Update now?"
                ),
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
        self.restart_with = launcher
        self.quit_app()

    def show_window(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _check_requests(self) -> None:
        if Control(self.root_dir / self._log_dir).show_window.consume():
            self.show_window()

    def nativeEvent(self, event_type: Any, message: Any) -> Any:
        # The media keys arrive as Windows messages to this window.
        if self.media is not None and self.media.handle_native(event_type, message):
            return True, 0
        return super().nativeEvent(event_type, message)

    def _refresh_media(self) -> None:
        if self.media is not None:
            self.media.refresh()

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.show_window()

    # ----- a link dragged onto the window -----

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if link_in(event.mimeData()) is not None:
            event.acceptProposedAction()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        if link_in(event.mimeData()) is not None:
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        """Anywhere on the window, as on the playback card: the link goes into the queue."""
        if (link := link_in(event.mimeData())) is not None:
            event.acceptProposedAction()
            self.playback.add_link(link)

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._quitting or not self.runner.running:
            event.accept()
            self.quit_app()
            return
        event.ignore()
        if self._tray is None:
            answer = QMessageBox.question(
                self, desktop.APP_NAME, t("Music is playing. Stop it and close the program?")
            )
            if answer == QMessageBox.StandardButton.Yes:
                self.quit_app()
            return
        self.hide()
        if not self._tray_hint_shown:
            self._tray_hint_shown = True
            self._tray.showMessage(
                desktop.APP_NAME,
                t(
                    "The music keeps playing. The Music Bot icon is next to the clock. To "
                    "stop the music and close the program, choose “Quit the program”."
                ),
                QSystemTrayIcon.MessageIcon.Information,
                8000,
            )

    def quit_app(self) -> None:
        if self._quitting:
            return
        self._quitting = True
        if self.runner.running:
            self._set_status(
                theme.AMBER, t("Stopping the music…"), t("The program will close by itself.")
            )
            self._set_toggle(t("Stopping…"), primary=False, enabled=False)
            self.runner.stop()
            return
        if self.hosting is not None:
            self.hosting.shutdown()
        if self.media is not None:
            self.media.release()
        if self._tray is not None:
            self._tray.hide()
        QApplication.quit()
