"""Running the bot process itself: what the launcher starts and restarts."""

import logging
import os
import sys
from logging.handlers import RotatingFileHandler

import discord

from ..core.config import Settings
from ..core.i18n import set_language, t
from ..music.bot import MusicBot
from .control import (
    ALREADY_RUNNING_TEXT,
    EXIT_ALREADY_RUNNING,
    EXIT_CONFIG_ERROR,
    EXIT_LOGIN_FAILED,
    NO_TOKEN_TEXT,
    SUPERVISED_ENV,
    Control,
    InstanceLock,
)

log = logging.getLogger("music_bot")


def _setup_logging(settings: Settings) -> None:
    level = logging.getLevelNamesMapping()[settings.log_level]
    discord.utils.setup_logging(level=level, root=True)

    settings.log_dir.mkdir(parents=True, exist_ok=True)
    file_handler = RotatingFileHandler(
        settings.log_dir / "bot.log", maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(
        logging.Formatter(
            "[{asctime}] [{levelname:<8}] {name}: {message}", "%Y-%m-%d %H:%M:%S", style="{"
        )
    )
    logging.getLogger().addHandler(file_handler)


def run_bot(settings: Settings) -> int:
    """Run the bot until it stops and return the process exit code."""
    set_language(settings.language)  # the language of the bot's messages in Discord
    if settings.discord_token is None:
        print(t(NO_TOKEN_TEXT), file=sys.stderr)
        return EXIT_CONFIG_ERROR

    control = Control(settings.log_dir)
    supervised = bool(os.environ.get(SUPERVISED_ENV))
    lock: InstanceLock | None = None
    if not supervised:  # started by the control window: the window already holds the lock
        lock = InstanceLock(control.lock_path)
        if not lock.acquire():
            print(t(ALREADY_RUNNING_TEXT), file=sys.stderr)
            return EXIT_ALREADY_RUNNING
        control.stop.consume()  # a leftover from an earlier session

    try:
        _setup_logging(settings)
        bot = MusicBot(settings, control=control, supervised=supervised)
        try:
            bot.run(settings.discord_token.get_secret_value(), log_handler=None)
        except discord.LoginFailure:
            log.error(t("Discord rejected the token. Enter it again on the Settings page."))
            return EXIT_LOGIN_FAILED
        return bot.exit_code
    finally:
        if lock is not None:
            lock.release()
