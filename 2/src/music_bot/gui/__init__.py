"""The control window of the bot (Qt). `run_gui` is what the `music-bot` command starts."""

import os
import sys
import time
import traceback
from pathlib import Path
from types import TracebackType

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication, QMainWindow, QMessageBox

from ..core import version
from ..core.config import ConfigError, Settings, load_settings
from ..core.i18n import t
from ..host import desktop
from ..host.control import Control, InstanceLock
from . import theme
from .client import ClientWindow
from .window import ASSETS, MainWindow, app_icon

__all__ = ["ClientWindow", "MainWindow", "create_app", "run_gui"]


def create_app() -> QApplication:
    """The Qt application with the look of Music Bot applied."""
    existing = QApplication.instance()
    app = existing if isinstance(existing, QApplication) else QApplication(sys.argv[:1])
    app.setApplicationName(desktop.APP_NAME)
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))
    theme.apply(ASSETS)
    app.setWindowIcon(app_icon())
    # Closing the window only hides it to the tray while the bot runs.
    app.setQuitOnLastWindowClosed(False)
    return app


def _install_error_reporting(log_dir: Path) -> None:
    """Under pythonw nothing is printed anywhere: log unexpected errors and show them."""

    def report(
        kind: type[BaseException], error: BaseException, trace: TracebackType | None
    ) -> None:
        if issubclass(kind, KeyboardInterrupt):
            return
        details = "".join(traceback.format_exception(kind, error, trace))
        path = log_dir / "window-errors.log"
        try:
            log_dir.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as file:
                file.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}]\n{details}\n")
        except OSError:
            pass
        QMessageBox.critical(
            None,
            desktop.APP_NAME,
            t(
                "The program hit an error:\n\n{kind}: {error}\n\nDetails were written to "
                "the file:\n{value}",
                kind=kind.__name__,
                error=error,
                value=path.resolve(),
            ),
        )

    sys.excepthook = report


def run_gui(root: Path, *, launcher: Path | None = None) -> int:
    """`launcher` is the client MusicBot.exe that started the window, if it was found."""
    desktop.set_taskbar_identity()
    app = create_app()
    settings: Settings | None
    try:
        settings = load_settings()
    except ConfigError:
        settings = None
    log_dir = settings.log_dir if settings is not None else Path("logs")
    if settings is not None:
        theme.apply(ASSETS, settings.theme, settings.accent, settings.skin)
    control = Control(root / log_dir)
    version.remember_launcher(root / log_dir, launcher)

    window_lock = InstanceLock(control.window_lock_path)
    if not window_lock.acquire():
        control.show_window.send()  # already open: bring that window to the front
        return 0

    _install_error_reporting(root / log_dir)
    # MUSIC_BOT_NO_PROMPTS is for automated runs: no questions (shortcut, name) at all.
    prompts = not os.environ.get("MUSIC_BOT_NO_PROMPTS")
    window: QMainWindow
    if settings is not None and settings.simple_mode:
        # Installed by the client MusicBot.exe: one button and nothing to set up.
        window = ClientWindow(root, first_run_prompts=prompts)
    else:
        window = MainWindow(root, first_run_prompts=prompts)
    desktop.use_dark_title_bar(int(window.winId()), theme.dark)
    window.show()
    try:
        code = app.exec()
    finally:
        window_lock.release()
    # "Update and restart": MusicBot.exe installs the new code once this window is gone.
    restart = getattr(window, "restart_with", None)
    if isinstance(restart, Path):
        desktop.start_detached(restart)
    return code
