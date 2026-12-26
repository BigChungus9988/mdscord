"""The control window: wires the pages to the bot runner, the settings and the desktop."""

import contextlib
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, QStandardPaths, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import (
    QAction,
    QCloseEvent,
    QDesktopServices,
    QDragEnterEvent,
    QDragMoveEvent,
    QDropEvent,
    QGuiApplication,
    QIcon,
)
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFileDialog,
    QHBoxLayout,
    QMainWindow,
    QMenu,
    QMessageBox,
    QStackedWidget,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from ..core import i18n, version
from ..core.config import ConfigError, Settings, load_settings
from ..core.envfile import update_env_file
from ..core.i18n import t
from ..host import client_exe, desktop, youtube_cookies
from ..host.control import (
    EXIT_ALREADY_RUNNING,
    EXIT_CONFIG_ERROR,
    EXIT_LOGIN_FAILED,
    EXIT_OK,
    Control,
)
from ..host.doctor import CheckResult, iter_results, summarize
from ..host.hosting import View
from ..host.pack import Archive, create_archive, default_archive_name, format_size
from ..host.runner import BotRunner, Event, Finished, LogLine, Online, Phase, PhaseChanged
from ..host.token_setup import (
    DEVELOPER_PORTAL,
    TokenCheck,
    bot_id_from_token,
    check_token_online,
    clean_token,
    invite_url,
    save_token,
    token_problem,
)
from . import theme
from .cookies import cookies_failed_text, saved_cookies_state
from .experimental import switch as experiment
from .experimental.switch import ExperimentBox
from .gift import GiftButton
from .hosting import CoordinatorFactory, HostingWatch, describe, discord_coordinator, saved_session
from .media import MediaControls
from .pages import (
    BehaviorValues,
    BotPage,
    BuildPage,
    BuildValues,
    LogPage,
    SettingsPage,
    TransferPage,
)
from .playback import link_in
from .setup import SetupDialog
from .side import HostCard, NavButton, Sidebar, section_label
from .widgets import LanguageSwitch, ResultState, WindowFit, art_label, brand_plate, button

ASSETS = theme.ASSETS


class _Bridge(QObject):
    """Carries things from background threads into the window's thread."""

    runner_event = Signal(object)
    call = Signal(object)


class MainWindow(QMainWindow):
    def __init__(
        self,
        root_dir: Path,
        *,
        first_run_prompts: bool = True,
        hosting: CoordinatorFactory | None = discord_coordinator,
    ) -> None:
        super().__init__()
        self.root_dir = root_dir
        self.settings: Settings | None = None
        self.config_error: str | None = None
        self._archive: Path | None = None
        self._built_exe: Path | None = None
        # Who hosts the bot among the computers that share the token (None: no check at all).
        self._hosting_factory = hosting
        self._session: str | None = None  # read from the runtime folder when needed
        self.hosting: HostingWatch | None = None
        self._hosting_key: tuple[object, ...] | None = None
        self._handover_to: str | None = None
        self._waiting_for_host = False  # a claim or a takeover is under way
        self._quitting = False
        self._tray_hint_shown = False
        # The last "starting / online / stopping" event: shown again after a language switch.
        self._last_state: Event | None = None
        self.setup_dialog: SetupDialog | None = None
        self.media: MediaControls | None = None
        self._checking = False  # a self-check runs; kept through page rebuilds
        self._online_since: float | None = None  # when the bot came online (time.monotonic)
        self._check_results: list[CheckResult] = []

        self._bridge = _Bridge()
        self._bridge.runner_event.connect(self._on_runner_event)
        self._bridge.call.connect(lambda function: function())
        self.runner = BotRunner(root_dir, self._bridge.runner_event.emit)

        self.setWindowTitle(desktop.APP_NAME)
        with contextlib.suppress(ConfigError):
            loaded = load_settings()
            i18n.set_language(loaded.language)
            theme.apply(ASSETS, loaded.theme, loaded.accent, loaded.skin)
            theme.set_layout(loaded.layout)
            theme.set_animation(loaded.animation)
            experiment.set_enabled(loaded.experimental)
            experiment.set_favorite(loaded.experiment_favorite)
        # Each layout has its own usual, smallest and largest window size.
        self._fit = WindowFit(self, "main", lambda: getattr(self, "bot_page", None))
        self.setAcceptDrops(True)  # a link dragged from a browser goes into the queue
        self._fit.apply(resize=True)
        self._build()
        QGuiApplication.styleHints().colorSchemeChanged.connect(self._system_look_changed)
        experiment.state.favorite_changed.connect(self._save_favorite)
        self.media = MediaControls(lambda: self.bot_page.playback, lambda: int(self.winId()))
        self._tray = self._build_tray()
        self._reload_settings()
        self._show_idle_status()

        # A second start of the program asks this window to come to the front.
        self._requests = QTimer(self)
        self._requests.timeout.connect(self._check_requests)
        self._requests.start(400)

        if self.settings is not None and self.settings.discord_token is None:
            self._select_page(1)  # nothing works without a token: start there
        elif self.settings is not None and self.settings.start_on_open:
            QTimer.singleShot(300, self.start_bot)
        if first_run_prompts:
            if self.settings is not None and self.settings.discord_token is None:
                # The very first start: the setup steps also offer the desktop shortcut.
                QTimer.singleShot(500, self.open_setup)
            else:
                QTimer.singleShot(800, self._offer_shortcut_once)

    # ----- layout -----

    def _build(self) -> None:
        root = QWidget()
        root.setObjectName("root")
        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        sidebar = Sidebar()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(224 if theme.player_layout() else 210)
        side = QVBoxLayout()
        sidebar.set_layout(side)
        side.setContentsMargins(14, 20, 14, 16)
        side.setSpacing(6)

        player = theme.player_layout()
        side.addWidget(self._build_brand())
        side.addSpacing(18 if not theme.decor("plate") else 22)

        self.bot_page = BotPage()
        if self._checking:
            # A language or look change in the middle of a self-check: the new page goes on
            # showing it, and its link stays off, so that a second check can't start.
            self.bot_page.run_check.setEnabled(False)
            self.bot_page.check.start()
            for result in self._check_results:
                self.bot_page.check.add_result(result)
        self.settings_page = SettingsPage()
        self.build_page = BuildPage()
        self.transfer_page = TransferPage()
        self.log_page = LogPage(self.bot_page.logs)
        self.pages = QStackedWidget()
        self._nav = QButtonGroup(root)
        self._nav.setExclusive(True)
        for index, (title, shape, page) in enumerate(
            (
                (t("Bot"), "power", self.bot_page),
                (t("Settings"), "gear", self.settings_page),
                (t("Client exe"), "box", self.build_page),
                (t("Transfer"), "swap", self.transfer_page),
                (t("Log"), "terminal", self.log_page),
            )
        ):
            self.pages.addWidget(page)
            nav = NavButton(title, shape)
            nav.clicked.connect(lambda _checked=False, i=index: self._select_page(i))
            self._nav.addButton(nav, index)
            side.addWidget(nav)
        # The library: shortcuts to the two tabs of the card on the Bot page.
        self.recent_link = NavButton(t("Recent"), "clock", checkable=False)
        self.recent_link.clicked.connect(lambda: self._show_library("history"))
        self.playlists_link = NavButton(t("Playlists"), "list", checkable=False)
        self.playlists_link.clicked.connect(lambda: self._show_library("saved"))
        if player:
            library = section_label(t("Library"))
            side.addWidget(library)
            side.addWidget(self.recent_link)
            side.addWidget(self.playlists_link)
            sidebar.optional.append([library, self.recent_link, self.playlists_link])
        else:
            self.recent_link.setParent(sidebar)
            self.playlists_link.setParent(sidebar)
            self.recent_link.hide()
            self.playlists_link.hide()
        self.bot_page.library.counts_changed.connect(self._show_library_counts)
        self._show_library_counts()
        side.addStretch(1)
        # The skin's picture, or, in the player look of the others, who hosts the bot.
        side_art = None if theme.decor("vu") else art_label("side", 182, 190)
        self.host_card = HostCard()
        settings = getattr(self, "settings", None)
        self.host_card.set_host(settings.display_host_name if settings is not None else "")
        self.host_card.set_online(self._online_since)
        if side_art is not None:
            side.addWidget(side_art)
            sidebar.optional.append([side_art])
        if player and side_art is None:
            side.addWidget(self.host_card)
            sidebar.optional.append([self.host_card])
        else:
            self.host_card.setParent(sidebar)
            self.host_card.hide()
        # In Ukrainian, a gift box adds the track set on the Client exe page.
        self.gift = GiftButton(size=64)
        self.gift.clicked.connect(lambda: self.gift.open(self.bot_page.playback))
        side.addWidget(self.gift, alignment=Qt.AlignmentFlag.AlignHCenter)
        setup = NavButton(t("Setup steps"), "sparkle", checkable=False, upper=False)
        setup.setProperty("kind", "setup")
        setup.hint = t("Token, invite, cookies and start, one step at a time")
        setup.setToolTip(setup.hint)
        setup.clicked.connect(self.open_setup)
        side.addWidget(setup)
        # The experimental version: absurd controls (experimental/switch.py), at the bottom.
        self.experiment_box = ExperimentBox(stacked=True)
        self.experiment_box.toggled.connect(self.set_experimental)
        self.experiment_box.lab_requested.connect(
            lambda: self.bot_page.playback.experiment.open_lab()
        )
        side.addWidget(self.experiment_box)
        side.addSpacing(4)
        self.language_switch = LanguageSwitch()
        self.language_switch.setToolTip("Language / Мова / Язык")
        self.language_switch.changed.connect(self.set_language)
        quit_button = button(t("Quit") if player else t("Quit the program"), kind="nav")
        quit_button.clicked.connect(self.quit_app)
        if player:
            # The languages and Quit share the last line, as in a music app.
            quit_button.setProperty("kind", "lang")
            bottom = QHBoxLayout()
            bottom.setContentsMargins(0, 0, 0, 0)
            bottom.addWidget(self.language_switch, stretch=1)
            bottom.addWidget(quit_button)
            side.addLayout(bottom)
        else:
            side.addWidget(self.language_switch)
            side.addSpacing(6)
            side.addWidget(quit_button)
        # The version goes in the title bar: the sidebar has no height to spare.
        self.setWindowTitle(f"{desktop.APP_NAME} · {version.installed(self.root_dir).describe()}")

        layout.addWidget(sidebar)
        layout.addWidget(self.pages, stretch=1)
        self.setCentralWidget(root)
        self._select_page(0)

        self.bot_page.toggle_requested.connect(self.toggle_bot)
        self.bot_page.take_over_requested.connect(self.take_over_bot)
        self.bot_page.invite_requested.connect(self._open_invite)
        self.bot_page.copy_invite_requested.connect(self._copy_invite)
        self.bot_page.open_logs_requested.connect(self._open_logs)
        self.settings_page.open_portal_requested.connect(lambda: self._open_url(DEVELOPER_PORTAL))
        self.settings_page.save_token_requested.connect(self._save_token)
        self.settings_page.save_behavior_requested.connect(self._save_behavior)
        self.settings_page.choose_cookies_requested.connect(self._choose_cookies)
        self.settings_page.take_cookies_requested.connect(lambda: self._take_cookies())
        self.settings_page.delete_cookies_requested.connect(self._delete_cookies)
        self.settings_page.look.changed.connect(self.set_look)
        self.settings_page.look.skin_changed.connect(self.set_skin)
        self.settings_page.look.layout_changed.connect(self.set_layout)
        self.settings_page.look.animation_changed.connect(self.set_animation)
        self.bot_page.check_requested.connect(self._run_checks)
        self.transfer_page.pack_requested.connect(self._pack)
        self.transfer_page.reveal_archive_requested.connect(self._reveal_archive)
        self.transfer_page.shortcut_requested.connect(self._create_shortcut)
        self.build_page.build_requested.connect(self._build_exe)
        self.build_page.reveal_requested.connect(self._reveal_exe)
        self.build_page.gift_switched.connect(self._switch_gift)
        self.bot_page.playback.changed.connect(self._refresh_media)
        self._refresh_media()

    def _build_tray(self) -> QSystemTrayIcon | None:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return None
        tray = QSystemTrayIcon(QApplication.windowIcon(), self)
        tray.setToolTip(desktop.APP_NAME)
        menu = QMenu()
        self._tray_show = QAction(t("Open Music Bot"), menu)
        self._tray_show.triggered.connect(self.show_window)
        self._tray_toggle = QAction(t("Start bot"), menu)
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
        self._tray_menu = menu  # keep it alive: the tray does not own its menu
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
        self._retranslate()

    # ----- look -----

    def set_look(self, mode: str, accent: str) -> None:
        """Switch to dark or light and an accent color now, and remember them in .env."""
        theme.apply(ASSETS, mode, accent)
        update_env_file(
            self.root_dir / ".env",
            {"THEME": theme.mode, "ACCENT": theme.accent_name},
            example_path=self.root_dir / ".env.example",
        )
        self._redraw_look()

    def set_skin(self, name: str) -> None:
        """Switch to another skin now, and remember it in .env."""
        theme.apply(ASSETS, skin=name)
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

    def set_animation(self, on: bool) -> None:
        """Let the skin's picture move or keep it still, and remember it in .env."""
        theme.set_animation(on)
        update_env_file(
            self.root_dir / ".env",
            {"ANIMATION": None if on else "false"},
            example_path=self.root_dir / ".env.example",
        )
        self._redraw_look()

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

    def _system_look_changed(self) -> None:
        if theme.mode == "system":
            theme.apply(ASSETS)
            self._redraw_look()

    def _redraw_look(self) -> None:
        desktop.use_dark_title_bar(int(self.winId()), theme.dark)
        self._retranslate()  # the pages are drawn again in the new colors

    def _retranslate(self) -> None:
        """Build the pages again in the current language, keeping what they show."""
        index = self.pages.currentIndex()
        history = self.bot_page.history
        self._build()
        self.bot_page.replay(history)
        # Another language or skin may need a wider window (see fit_window).
        self._fit.apply(resize=False)
        if self._tray is not None:
            self._tray_show.setText(t("Open Music Bot"))
            self._tray_leave.setText(t("Quit the program"))
        self._reload_settings()
        if self.runner.running:
            self._set_toggle(t("Stop bot"), primary=False, enabled=True)
            if self._last_state is not None:
                self._on_runner_event(self._last_state, replay=True)
            else:
                self.bot_page.set_status(theme.AMBER, t("The bot is starting…"), "")
        elif self._waiting_for_host:
            self.bot_page.set_status(theme.AMBER, t("Checking…"), "")
            self._set_toggle(t("Waiting…"), primary=False, enabled=False)
        else:
            self._show_idle_status()
        if self.hosting is not None and self.hosting.view is not None:
            self._on_hosting_view(self.hosting.view)
        self._select_page(index)

    def _build_brand(self) -> QWidget:
        """The program's icon and name, and a line under the name (on a plate in some skins)."""
        icon = self.windowIcon() if not self.windowIcon().isNull() else QApplication.windowIcon()
        return brand_plate(icon)

    def _show_library(self, tab: str) -> None:
        """Open the Bot page at the library card, on its recent tracks or its playlists."""
        self._select_page(0)
        self.bot_page.library.show_tab(tab)
        self.bot_page.ensureWidgetVisible(self.bot_page.library, 0, 40)

    def _show_library_counts(self) -> None:
        library = self.bot_page.library
        self.recent_link.set_count(library.history_count())
        self.playlists_link.set_count(library.playlist_count())

    def _select_page(self, index: int) -> None:
        self.pages.setCurrentIndex(index)
        if self.pages.widget(index) is self.build_page:
            self._refresh_build_checks()
        if (nav := self._nav.button(index)) is not None:
            nav.setChecked(True)

    # ----- helpers -----

    def _in_background[T](
        self,
        work: Callable[[], T],
        done: Callable[[T], None],
        failed: Callable[[Exception], None],
    ) -> None:
        """Run `work` in a thread and hand its result (or error) back to the window's thread."""

        def target() -> None:
            try:
                result = work()
            except Exception as error:
                self._bridge.call.emit(lambda error=error: failed(error))
            else:
                self._bridge.call.emit(lambda: done(result))

        threading.Thread(target=target, daemon=True).start()

    @staticmethod
    def _open_url(url: str) -> None:
        QDesktopServices.openUrl(QUrl(url))

    @property
    def _log_dir(self) -> Path:
        return self.settings.log_dir if self.settings is not None else Path("logs")

    @property
    def _has_token(self) -> bool:
        return self.settings is not None and self.settings.discord_token is not None

    def _reload_settings(self) -> None:
        try:
            self.settings, self.config_error = load_settings(), None
        except ConfigError as error:
            self.settings, self.config_error = None, str(error)
        self._refresh_saved_cookies()
        self.bot_page.logs.set_folder(self.root_dir / self._log_dir)
        self.gift.set_track(
            self.settings.gift_track
            if self.settings is not None and self.settings.gift_enabled
            else None
        )
        if self.settings is None:
            return
        self.host_card.set_host(self.settings.display_host_name)
        if self.media is not None:
            self.media.set_keys_wanted(self.settings.media_keys)
        token = self.settings.discord_token
        self.settings_page.token_field.setText(token.get_secret_value() if token else "")
        self.settings_page.set_behavior(
            BehaviorValues(
                idle_minutes=max(1, round(self.settings.idle_timeout / 60)),
                alone_seconds=self.settings.alone_timeout,
                start_on_open=self.settings.start_on_open,
                cookies_file=str(self.settings.cookies_file or ""),
                host_name=self.settings.display_host_name,
                leave_when_idle=self.settings.leave_when_idle,
                leave_when_alone=self.settings.leave_when_alone,
                media_keys=self.settings.media_keys,
            )
        )
        self.build_page.set_values(
            BuildValues(
                repo=self.settings.github_repo or "",
                branch=self.settings.github_branch,
                gift=self.settings.gift_track or "",
                gift_on=self.settings.gift_enabled,
            )
        )
        self._refresh_build_checks()
        self.bot_page.playback.set_runtime_dir(self.root_dir / self.settings.log_dir)
        self.bot_page.library.set_folder(self.root_dir / self.settings.log_dir)
        self._update_hosting()
        self._update_playback()

    # ----- hosting -----

    def _update_hosting(self) -> None:
        """(Re)create the hosting watch when the token, the name or the channel has changed."""
        # While a claim or a takeover is under way, the watch is busy: replacing it would lose
        # the answer and leave the window waiting. It is checked again afterwards.
        if self._hosting_factory is None or self.runner.running or self._waiting_for_host:
            return
        settings = self.settings
        token = settings.discord_token if settings is not None else None
        key = (
            (token.get_secret_value(), settings.display_host_name, settings.hosting_channel_id)
            if settings is not None and token is not None
            else None
        )
        if key == self._hosting_key:
            return
        self._hosting_key = key
        if self.hosting is not None:
            self.hosting.shutdown()
            self.hosting.deleteLater()
            self.hosting = None
        self.bot_page.set_host_line("")
        if settings is None or key is None:
            return
        if self._session is None:
            self._session = saved_session(self.root_dir / settings.log_dir)
        self.hosting = HostingWatch(self._hosting_factory(settings, self._session), self)
        self.hosting.view_changed.connect(self._on_hosting_view)
        self.hosting.takeover_requested.connect(self._on_takeover_requested)
        self.hosting.refresh()

    def _on_hosting_view(self, view: View) -> None:
        self.bot_page.set_host_line(describe(view))
        self.bot_page.take_over.setVisible(
            view.kind == "other" and not self.runner.running and not self._waiting_for_host
        )
        self._update_playback()

    def _update_playback(self) -> None:
        """The playback card works while the bot runs here."""
        hosting_here = self.runner.running and self._last_state is not None
        view = self.hosting.view if self.hosting is not None else None
        elsewhere = view is not None and view.kind == "other"
        if elsewhere:
            hint = t(
                "This works on the computer that plays the music. From here, use /play in Discord."
            )
        else:
            hint = t("Start the bot to use this.")
        self.bot_page.playback.set_hosting_here(hosting_here, hint, elsewhere=elsewhere)

    def _on_takeover_requested(self, name: str) -> None:
        if not self.runner.running:
            return
        self._handover_to = name
        self.bot_page.add_event(
            t("{name} is taking over the bot: stopping it here.", name=name), "warning"
        )
        self.runner.stop()

    def _on_claimed(self, view: View) -> None:
        self._waiting_for_host = False
        if self.runner.running or self.settings is None:
            return
        if view.kind == "other":
            host = view.host or t("someone else")
            self.bot_page.set_status(
                theme.AMBER,
                t("The bot is hosted by {host} now", host=host),
                t(
                    "Two copies of the bot would answer every command twice, so it is not "
                    "started here. You can take over the bot: then it stops there."
                ),
            )
            if view.detail:
                self.bot_page.add_event(
                    t(
                        "The bot is not started: {host} did not hand it over ({detail}).",
                        host=host,
                        detail=view.detail,
                    )
                )
            self._set_toggle(t("Start bot"), primary=True, enabled=True)
            self.bot_page.take_over.show()
            self._update_hosting()  # the settings may have changed while it waited
            return
        if view.kind == "unavailable":
            self.bot_page.add_event(
                t(
                    "Could not check whether someone else hosts the bot ({detail}). Starting "
                    "anyway.",
                    detail=view.detail,
                ),
                "warning",
            )
        self.bot_page.take_over.hide()
        self.bot_page.set_status(theme.AMBER, t("The bot is starting…"), "")
        self._set_toggle(t("Stop bot"), primary=False, enabled=True)
        self.runner.start(self.settings)

    def take_over_bot(self) -> None:
        if (
            self.runner.running
            or self.hosting is None
            or not self._has_token
            or self._waiting_for_host
        ):
            return
        host = self.hosting.view.host if self.hosting.view else None
        self.bot_page.take_over.hide()
        self.bot_page.set_status(
            theme.AMBER,
            t("Asking {value} to hand over the bot…", value=host or t("the host")),
            t("This usually takes up to half a minute."),
        )
        self._set_toggle(t("Waiting…"), primary=False, enabled=False)
        self._waiting_for_host = True
        self.hosting.take_over(self._on_claimed)

    # ----- status -----

    def _show_idle_status(self) -> None:
        page = self.bot_page
        page.set_invite_enabled(self._has_token)
        if self.config_error is not None:
            page.set_status(
                theme.RED,
                t("Error in the settings"),
                t(
                    "Fix the .env file in the program folder:\n{config_error}",
                    config_error=self.config_error,
                ),
            )
            self._set_toggle(t("Start bot"), primary=True, enabled=False)
        elif not self._has_token:
            page.set_status(
                theme.AMBER, t("Token needed"), t("Open Settings and enter the bot token.")
            )
            self._set_toggle(t("Start bot"), primary=True, enabled=False)
        else:
            page.set_status(theme.GRAY, t("Bot stopped"), t("Press “Start bot”."))
            self._set_toggle(t("Start bot"), primary=True, enabled=True)

    def _set_toggle(self, text: str, *, primary: bool, enabled: bool) -> None:
        self.bot_page.set_toggle(text, primary=primary, enabled=enabled)
        if self._tray is not None:
            self._tray_toggle.setText(text)
            self._tray_toggle.setEnabled(enabled)

    def _on_runner_event(self, event: Event, *, replay: bool = False) -> None:
        page = self.bot_page
        if isinstance(event, (PhaseChanged, Online)):
            self._last_state = event
        elif isinstance(event, Finished):
            self._last_state = None
        match event:
            case LogLine(text, severity):
                page.add_event(text, severity)
            case PhaseChanged(Phase.UPDATING):
                page.set_status(theme.AMBER, t("The bot is starting…"), t("Checking for updates."))
            case PhaseChanged(Phase.CONNECTING):
                page.set_status(theme.AMBER, t("The bot is starting…"), t("Connecting to Discord."))
            case PhaseChanged(Phase.WAITING, seconds):
                page.set_status(
                    theme.RED,
                    t("Failure, restarting soon"),
                    t(
                        "The bot stopped because of an error. Next attempt in {seconds} s. See "
                        "the Log page for what happened.",
                        seconds=seconds,
                    ),
                )
            case PhaseChanged(Phase.STOPPING):
                page.set_status(theme.AMBER, t("The bot is stopping…"), "")
                self._set_toggle(t("Stopping…"), primary=False, enabled=False)
            case Online(bot_name, guilds):
                detail = t(
                    "Online as “{bot_name}”. Servers: {guilds}.", bot_name=bot_name, guilds=guilds
                )
                if guilds == 0:
                    detail += t(" The bot has not been added to any server yet: invite it.")
                page.set_status(theme.GREEN, t("The bot is running"), detail)
                if self._online_since is None:
                    self._online_since = time.monotonic()
                self.host_card.set_online(self._online_since)
                if not replay:
                    page.add_event(
                        t(
                            "The bot is online as “{bot_name}”. Servers: {guilds}.",
                            bot_name=bot_name,
                            guilds=guilds,
                        )
                    )
                if self._tray is not None:
                    self._tray.setToolTip(
                        t("{APP_NAME}: the bot is running", APP_NAME=desktop.APP_NAME)
                    )
            case Finished(exit_code):
                self._on_finished(exit_code)
        self._update_playback()

    def _on_finished(self, exit_code: int) -> None:
        self._online_since = None
        self.host_card.set_online(None)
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
            self.bot_page.set_status(
                theme.GRAY,
                t("{handover_to} took over the bot", handover_to=self._handover_to),
                t(
                    "The music now plays at that person's. You can start it here again with "
                    "“Start bot”."
                ),
            )
            self._handover_to = None
            return
        if exit_code == EXIT_LOGIN_FAILED:
            self.bot_page.set_status(
                theme.RED,
                t("Discord rejected the token"),
                t("Open Settings, get a new token and save it."),
            )
            self.show_window()
        elif exit_code == EXIT_ALREADY_RUNNING:
            self.bot_page.set_status(
                theme.RED,
                t("The bot is already running"),
                t("It runs in another window or program."),
            )
        elif exit_code not in (EXIT_OK, EXIT_CONFIG_ERROR):
            self.bot_page.set_status(
                theme.RED,
                t("The bot stopped because of an error"),
                t("See the Log page for what happened."),
            )

    # ----- the bot -----

    def toggle_bot(self) -> None:
        if self.runner.running:
            self.stop_bot()
        else:
            self.start_bot()

    def start_bot(self) -> None:
        if (
            self.runner.running
            or self.settings is None
            or not self._has_token
            or self._waiting_for_host
        ):
            return
        if self.hosting is None:
            self._on_claimed(View("me"))
            return
        self.bot_page.take_over.hide()
        self.bot_page.set_status(
            theme.AMBER,
            t("The bot is starting…"),
            t("Checking whether someone else hosts the bot."),
        )
        self._set_toggle(t("Checking…"), primary=False, enabled=False)
        self._waiting_for_host = True
        self.hosting.claim(self._on_claimed)

    def stop_bot(self) -> None:
        self.runner.stop()

    # ----- invite -----

    def _invite_url(self, show: Callable[[ResultState, str], None] | None = None) -> str | None:
        if self.settings is None or self.settings.discord_token is None:
            return None
        bot_id = bot_id_from_token(self.settings.discord_token.get_secret_value())
        if bot_id is None:
            (show or self.bot_page.invite_result.show_result)(
                "error", t("The bot can't be identified from this token. Enter the token again.")
            )
            return None
        return invite_url(bot_id)

    def _open_invite(self) -> None:
        if (url := self._invite_url()) is not None:
            self._open_url(url)
            self.bot_page.invite_result.show_result(
                "ok",
                t("The link is open in the browser. Choose your server and press “Authorize”."),
            )

    def _copy_invite(self) -> None:
        if (url := self._invite_url()) is not None:
            QGuiApplication.clipboard().setText(url)
            self.bot_page.invite_result.show_result("ok", t("Link copied."))

    def _open_logs(self) -> None:
        desktop.open_folder(self.root_dir / self._log_dir)

    # ----- settings -----

    def _save_token(self) -> None:
        self._check_and_save_token(
            self.settings_page.token_field.text(),
            lambda state, text: self.settings_page.token_result.show_result(state, text),
            lambda busy: self.settings_page.set_token_busy(busy),
        )

    def _check_and_save_token(
        self,
        text: str,
        show: Callable[[ResultState, str], None],
        set_busy: Callable[[bool], None],
        saved: Callable[[], None] | None = None,
    ) -> None:
        token = clean_token(text)
        if problem := token_problem(token):
            show("error", problem)
            return
        set_busy(True)
        show("busy", t("Checking the token…"))
        self._in_background(
            lambda: check_token_online(token),
            lambda check: self._on_token_checked(token, check, show, set_busy, saved),
            lambda error: self._on_token_checked(
                token, TokenCheck("unreachable", detail=str(error)), show, set_busy, saved
            ),
        )

    def _on_token_checked(
        self,
        token: str,
        check: TokenCheck,
        show: Callable[[ResultState, str], None],
        set_busy: Callable[[bool], None],
        saved: Callable[[], None] | None,
    ) -> None:
        set_busy(False)
        if check.status == "invalid":
            show(
                "error",
                t(
                    "Discord rejected this token. Maybe it was not copied completely or was "
                    "already reset. Press Reset Token again and paste the new token."
                ),
            )
            return
        if check.status == "unreachable":
            answer = QMessageBox.question(
                self.setup_dialog if self.setup_dialog is not None else self,
                desktop.APP_NAME,
                t(
                    "Could not reach Discord to check the token ({detail}).\n\nSave the token "
                    "without checking?",
                    detail=check.detail,
                ),
            )
            if answer != QMessageBox.StandardButton.Yes:
                show("warn", t("The token was not saved."))
                return

        had_token = self._has_token
        save_token(self.root_dir / ".env", token, example_path=self.root_dir / ".env.example")
        self._reload_settings()
        name = (
            t(" The bot is called “{bot_name}”.", bot_name=check.bot_name) if check.bot_name else ""
        )
        message = t("The token is valid and saved.") if check.status == "ok" else t("Token saved.")
        if self.runner.running:
            message += t("{name} It takes effect after the bot restarts.", name=name)
        elif had_token or saved is not None:
            message += name
        else:
            message += t("{name} Now open the Bot page and invite it to a server.", name=name)
        show("ok", message)
        if saved is not None:
            saved()
        if not self.runner.running:
            self._show_idle_status()

    # ----- setup steps -----

    def open_setup(self) -> None:
        if self.setup_dialog is not None:
            self.setup_dialog.raise_()
            self.setup_dialog.activateWindow()
            return
        dialog = SetupDialog(self, has_token=self._has_token)
        dialog.open_portal_requested.connect(lambda: self._open_url(DEVELOPER_PORTAL))
        dialog.save_token_requested.connect(self._setup_save_token)
        dialog.invite_requested.connect(self._setup_invite)
        dialog.take_cookies_requested.connect(lambda: self._take_cookies(self._setup_report))
        dialog.finished_setup.connect(self._finish_setup)
        dialog.finished.connect(self._forget_setup)
        self.setup_dialog = dialog
        self._refresh_saved_cookies()
        dialog.open()

    def _forget_setup(self) -> None:
        if self.setup_dialog is not None:
            self.setup_dialog.deleteLater()
        self.setup_dialog = None
        # Whatever happened there, the desktop shortcut was offered: don't ask again.
        marker = self.root_dir / self._log_dir / "shortcut-offered"
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.touch()

    # The dialog may be closed before a background check ends: report to it only if it's open.

    def _setup_report(self, state: ResultState, text: str) -> None:
        if self.setup_dialog is not None:
            self.setup_dialog.cookies_result.show_result(state, text)

    def _setup_token_report(self, state: ResultState, text: str) -> None:
        if self.setup_dialog is not None:
            self.setup_dialog.show_token_result(state, text)

    def _setup_token_busy(self, busy: bool) -> None:
        if self.setup_dialog is not None:
            self.setup_dialog.set_token_busy(busy)

    def _setup_token_saved(self) -> None:
        if self.setup_dialog is not None:
            self.setup_dialog.mark_token_saved()

    def _setup_save_token(self, text: str) -> None:
        self._check_and_save_token(
            text, self._setup_token_report, self._setup_token_busy, self._setup_token_saved
        )

    def _setup_invite(self) -> None:
        dialog = self.setup_dialog
        if dialog is None:
            return
        if (url := self._invite_url(dialog.invite_result.show_result)) is not None:
            self._open_url(url)
            dialog.invite_result.show_result(
                "ok",
                t("The link is open in the browser. Choose your server and press “Authorize”."),
            )

    def _finish_setup(self, start: bool, shortcut: bool) -> None:
        if shortcut:
            self._create_shortcut()
        self._select_page(0)
        if start:
            self.start_bot()

    def _choose_cookies(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            t("YouTube cookies file"),
            str(self.root_dir),
            t("Text files (*.txt);;All files (*)"),
        )
        if path:
            self.settings_page.cookies_file.setText(path)

    def _save_behavior(self) -> None:
        page = self.settings_page
        values = page.behavior()
        if values.cookies_file and not Path(values.cookies_file).is_file():
            page.behavior_result.show_result("error", t("Cookies file not found. Choose it again."))
            return
        update_env_file(
            self.root_dir / ".env",
            {
                "LEAVE_WHEN_IDLE": None if values.leave_when_idle else "false",
                "IDLE_TIMEOUT": str(values.idle_minutes * 60),
                "LEAVE_WHEN_ALONE": None if values.leave_when_alone else "false",
                "ALONE_TIMEOUT": str(values.alone_seconds),
                "START_ON_OPEN": "true" if values.start_on_open else None,
                "MEDIA_KEYS": None if values.media_keys else "false",
                "COOKIES_FILE": values.cookies_file or None,
                "HOST_NAME": values.host_name or None,
            },
            example_path=self.root_dir / ".env.example",
        )
        self._reload_settings()
        if self.config_error is not None:
            page.behavior_result.show_result(
                "error", t("Could not save: {config_error}", config_error=self.config_error)
            )
        elif self.runner.running:
            page.behavior_result.show_result(
                "ok", t("Saved. The changes apply after the bot restarts.")
            )
        else:
            page.behavior_result.show_result("ok", t("Saved."))

    # ----- cookies taken from the browser -----

    @property
    def _saved_cookies_path(self) -> Path:
        return self.root_dir / youtube_cookies.SAVED_COOKIES_FILE

    def _refresh_saved_cookies(self) -> None:
        status, can_take, saved = self._saved_cookies_state()
        self.settings_page.show_saved_cookies(status, can_take=can_take, saved=saved)
        if self.setup_dialog is not None:
            self.setup_dialog.show_cookies(status, can_take=can_take)

    def _saved_cookies_state(self) -> tuple[str, bool, bool]:
        """What to show about the saved cookies, whether they can be taken, whether saved."""
        chosen = self.settings.cookies_file if self.settings is not None else None
        return saved_cookies_state(self._saved_cookies_path, chosen)

    def _settings_cookies_report(self, state: ResultState, text: str) -> None:
        self.settings_page.cookies_result.show_result(state, text)  # the page may be rebuilt

    def _take_cookies(self, show: Callable[[ResultState, str], None] | None = None) -> None:
        report = show or self._settings_cookies_report
        self.settings_page.show_saved_cookies(
            self.settings_page.cookies_status.text(), can_take=False, saved=False
        )
        if self.setup_dialog is not None:
            self.setup_dialog.take_cookies.setEnabled(False)
        report("busy", t("Reading the cookies from Firefox…"))
        path = self._saved_cookies_path
        self._in_background(
            lambda: youtube_cookies.take_from_firefox(path),
            lambda info: self._on_cookies_taken(report),
            lambda error: self._on_cookies_failed(error, report),
        )

    def _on_cookies_taken(self, report: Callable[[ResultState, str], None]) -> None:
        self._refresh_saved_cookies()
        if self.runner.running:
            message = t("Saved and encrypted. The bot uses them after it restarts.")
        else:
            message = t("Saved and encrypted. The bot will use them.")
        report("ok", message)

    def _on_cookies_failed(
        self, error: Exception, report: Callable[[ResultState, str], None]
    ) -> None:
        self._refresh_saved_cookies()
        report("error", cookies_failed_text(error))

    def _delete_cookies(self) -> None:
        page = self.settings_page
        try:
            youtube_cookies.delete(self._saved_cookies_path)
        except youtube_cookies.CookieError as error:
            page.cookies_result.show_result("error", str(error))
            return
        self._refresh_saved_cookies()
        if self.runner.running:
            message = t("Deleted. The bot keeps them in memory until it restarts.")
        else:
            message = t("Deleted.")
        page.cookies_result.show_result("ok", message)

    # ----- self-check -----

    def _run_checks(self) -> None:
        if self._checking:
            return  # one check at a time: two would mix their rows in one card
        if self.settings is None:
            self.bot_page.check.finish("error", t("Fix the error in the .env file first."))
            return
        settings = self.settings
        self._set_checking(True)
        self.bot_page.check.start()
        results: list[CheckResult] = []
        self._check_results = results

        def add(result: CheckResult) -> None:
            # On the window's thread, so that a page rebuilt meanwhile shows each row once.
            results.append(result)
            self.bot_page.check.add_result(result)

        def work() -> None:
            for result in iter_results(settings):
                self._bridge.call.emit(lambda result=result: add(result))

        def done(_: None) -> None:
            failed = any(result.status == "fail" for result in results)
            warned = any(result.status == "warn" for result in results)
            state = "error" if failed else "warn" if warned else "ok"
            self._set_checking(False)
            self.bot_page.check.finish(state, summarize(results))

        def failed(error: Exception) -> None:
            self._set_checking(False)
            self.bot_page.check.finish("error", t("The check failed: {error}", error=error))

        self._in_background(work, done, failed)

    def _set_checking(self, checking: bool) -> None:
        self._checking = checking
        self.bot_page.run_check.setEnabled(not checking)

    # ----- transfer -----

    def _pack(self) -> None:
        page = self.transfer_page
        include_token = page.include_token.isChecked()
        desktop_dir = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.DesktopLocation
        )
        suggested = Path(desktop_dir) / default_archive_name(with_secrets=include_token)
        chosen, _ = QFileDialog.getSaveFileName(
            self, t("Where to save the archive"), str(suggested), t("ZIP archive (*.zip)")
        )
        if not chosen:
            return
        output = Path(chosen)
        page.pack.setEnabled(False)
        page.show_archive(None)
        page.pack_result.show_result("busy", t("Creating the archive…"))
        skip = [self.root_dir / self._log_dir]
        cookies_file = self.settings.cookies_file if self.settings is not None else None
        cookies = [self.root_dir / cookies_file] if cookies_file is not None else []

        def done(archive: Archive) -> None:
            page.pack.setEnabled(True)
            self._archive = archive.path
            page.show_archive(archive.path)
            note = (
                t("The archive contains the token: don't show it to anyone.")
                if archive.has_secrets
                else t("The archive has no token: you will need to enter it on the new computer.")
            )
            page.pack_result.show_result(
                "ok",
                t(
                    "Archive ready: {path} ({size}). {note}",
                    path=archive.path,
                    size=format_size(archive.size),
                    note=note,
                ),
            )

        def failed(error: Exception) -> None:
            page.pack.setEnabled(True)
            page.pack_result.show_result(
                "error", t("Could not create the archive: {error}", error=error)
            )

        self._in_background(
            lambda: create_archive(
                self.root_dir,
                output,
                include_secrets=include_token,
                skip_dirs=skip,
                secret_paths=cookies,
            ),
            done,
            failed,
        )

    # ----- the exe with the token inside -----

    def _refresh_build_checks(self) -> None:
        settings = self.settings
        has_token = settings is not None and settings.discord_token is not None
        has_launcher = (self.root_dir / desktop.LAUNCHER_NAME).is_file()
        self.build_page.set_checks(
            [
                (
                    has_token,
                    t("Bot token is entered")
                    if has_token
                    else t("No token: enter it on the Settings page"),
                ),
                (
                    has_launcher,
                    t("MusicBot.exe is in the program folder")
                    if has_launcher
                    else t(
                        "No MusicBot.exe in the program folder: build it with powershell "
                        "-ExecutionPolicy Bypass -File launcher\\build.ps1"
                    ),
                ),
            ]
        )
        self.build_page.set_output(self.root_dir / client_exe.DEFAULT_OUTPUT)

    def _switch_gift(self, on: bool) -> None:
        """The "Include the gift" box: saved at once, and this window shows or hides the gift."""
        update_env_file(
            self.root_dir / ".env",
            {"GIFT_ENABLED": None if on else "false"},
            example_path=self.root_dir / ".env.example",
        )
        if self.settings is not None:
            self.settings = self.settings.model_copy(update={"gift_enabled": on})
            self.gift.set_track(self.settings.gift_track if on else None)

    def _save_build_values(self, values: BuildValues) -> None:
        """Build settings live in .env on this computer only (it is never committed)."""
        update_env_file(
            self.root_dir / ".env",
            {
                "GITHUB_REPO": values.repo or None,
                "GITHUB_BRANCH": None if values.branch == "main" else values.branch,
                "GIFT_TRACK": values.gift or None,
                "GIFT_ENABLED": None if values.gift_on else "false",
            },
            example_path=self.root_dir / ".env.example",
        )
        self._reload_settings()

    def _build_exe(self) -> None:
        page = self.build_page
        self._refresh_build_checks()
        values = page.values()
        values = BuildValues(
            repo=client_exe.normalize_repo(values.repo),
            branch=values.branch,
            gift=values.gift,
            gift_on=values.gift_on,
        )
        if problem := (
            client_exe.repo_problem(values.repo)
            or client_exe.branch_problem(values.branch)
            or client_exe.gift_problem(values.gift)
        ):
            page.result.show_result("error", problem)
            return
        self._save_build_values(values)
        settings = self.settings
        if settings is None or settings.discord_token is None:
            page.result.show_result("error", t("Enter the token on the Settings page first."))
            return
        base = self.root_dir / desktop.LAUNCHER_NAME
        if not base.is_file():
            page.result.show_result(
                "error",
                t(
                    "There is no MusicBot.exe in the program folder. Build it with: "
                    "powershell -ExecutionPolicy Bypass -File launcher\\build.ps1"
                ),
            )
            return
        output = self.root_dir / client_exe.DEFAULT_OUTPUT
        payload = client_exe.Payload(
            token=settings.discord_token.get_secret_value(),
            repo=values.repo,
            branch=values.branch,
            hosting_channel_id=settings.hosting_channel_id,
            gift_track=values.gift if values.gift_on else "",
        )
        page.build.setEnabled(False)
        page.reveal.hide()
        page.result.show_result("busy", t("Checking the repository and building the file…"))

        def work() -> tuple[Path, str | None]:
            warning = client_exe.check_repo_online(values.repo, values.branch)
            return client_exe.build(base, output, payload), warning

        def done(result: tuple[Path, str | None]) -> None:
            path, warning = result
            page.build.setEnabled(True)
            self._built_exe = path
            page.reveal.show()
            if warning:
                page.result.show_result(
                    "warn",
                    t(
                        "File built: {path}. But there is a problem: {warning}",
                        path=path,
                        warning=warning,
                    ),
                )
            else:
                page.result.show_result("ok", t("Done: {path}", path=path))

        def failed(error: Exception) -> None:
            page.build.setEnabled(True)
            page.result.show_result("error", t("Could not build the file: {error}", error=error))

        self._in_background(work, done, failed)

    def _reveal_exe(self) -> None:
        if self._built_exe is not None:
            desktop.reveal_file(self._built_exe)

    def _reveal_archive(self) -> None:
        if self._archive is not None:
            desktop.reveal_file(self._archive)

    def _create_shortcut(self) -> None:
        result = self.transfer_page.shortcut_result
        try:
            link = desktop.create_shortcut(self.root_dir / desktop.LAUNCHER_NAME)
        except OSError as error:
            result.show_result("error", t("Could not create the shortcut: {error}", error=error))
        else:
            result.show_result("ok", t("Shortcut created: {link}", link=link))

    def _offer_shortcut_once(self) -> None:
        """On the very first start in this folder, offer a desktop shortcut."""
        marker = self.root_dir / self._log_dir / "shortcut-offered"
        if marker.exists():
            return
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.touch()
        answer = QMessageBox.question(
            self, desktop.APP_NAME, t("Create a Music Bot shortcut on the desktop?")
        )
        if answer == QMessageBox.StandardButton.Yes:
            self._create_shortcut()

    # ----- window, tray, exit -----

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
        """Anywhere on the window: the link goes into the queue, and the Bot page shows it."""
        if (link := link_in(event.mimeData())) is not None:
            event.acceptProposedAction()
            self._select_page(self.pages.indexOf(self.bot_page))
            self.bot_page.playback.add_link(link)

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._quitting or not self.runner.running:
            event.accept()
            self.quit_app()
            return
        if self._tray is None:
            answer = QMessageBox.question(
                self, desktop.APP_NAME, t("The bot is running. Stop it and close the program?")
            )
            if answer == QMessageBox.StandardButton.Yes:
                self.quit_app()
            event.ignore()
            return
        # The bot keeps playing: the window only hides to the notification area.
        event.ignore()
        self.hide()
        if not self._tray_hint_shown:
            self._tray_hint_shown = True
            self._tray.showMessage(
                desktop.APP_NAME,
                t(
                    "The bot keeps running. The Music Bot icon is next to the clock. To stop "
                    "the bot and close the program, choose “Quit the program”."
                ),
                QSystemTrayIcon.MessageIcon.Information,
                8000,
            )

    def quit_app(self) -> None:
        """Stop the bot if it is running, then close the program."""
        if self._quitting:
            return
        self._quitting = True
        if self.runner.running:
            self.bot_page.set_status(
                theme.AMBER, t("The bot is stopping…"), t("The program will close by itself.")
            )
            self._set_toggle(t("Stopping…"), primary=False, enabled=False)
            self.runner.stop()
            return  # _on_finished closes the program once the bot has stopped
        if self.hosting is not None:
            self.hosting.shutdown()  # ends a claim or a takeover that is still waiting
        if self.media is not None:
            self.media.release()
        if self._tray is not None:
            self._tray.hide()
        QApplication.quit()


def app_icon() -> QIcon:
    icon = QIcon()
    for name in ("icon.ico", "icon.png"):
        path = ASSETS / name
        if path.is_file():
            icon.addFile(str(path))
    return icon
