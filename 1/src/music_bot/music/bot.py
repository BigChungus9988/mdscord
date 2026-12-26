"""The bot client, its command tree and error handling."""

import asyncio
import contextlib
import dataclasses
import logging
import time
from pathlib import Path

import discord
import imageio_ffmpeg
from discord import app_commands
from discord.ext import commands

from ..core import version
from ..core.config import Settings
from ..core.i18n import t, translate
from ..host.control import EXIT_OK, EXIT_RESTART, Control
from ..host.remote import (
    STATE_REFRESH_SECONDS,
    Mailbox,
    RemoteReply,
    RemoteRequest,
    RemoteState,
    TrackInfo,
)
from ..host.token_setup import invite_url
from . import ui, voice
from .cog import MusicCog
from .errors import MusicError
from .sources import TrackResolver

log = logging.getLogger(__name__)


def _same_state(state: RemoteState, last: RemoteState) -> bool:
    """Nothing the window shows changed (a track that plays on is not a change)."""
    if dataclasses.replace(state, updated=last.updated, position=last.position) != last:
        return False
    if state.paused or not state.moving or state.current is None:
        return abs(state.position - last.position) < 0.5
    # While it plays, the position moves with the clock; only a jump (a seek) counts.
    return abs((state.updated - state.position) - (last.updated - last.position)) < 1.0


def presence_text(host_name: str) -> str:
    """What the bot shows under its name, so that everybody sees whose computer plays."""
    return t("Hosted by {host_name} · /play", host_name=host_name)[:128]


def presence(settings: Settings) -> discord.BaseActivity:
    if not settings.display_host_name:  # the person has not given a name: do not invent one
        return discord.Activity(type=discord.ActivityType.listening, name="/play")
    return discord.CustomActivity(name=presence_text(settings.display_host_name))


# Discord languages that have translations of the slash command descriptions.
_DISCORD_LOCALES = {discord.Locale.ukrainian: "uk", discord.Locale.russian: "ru"}


class CatalogTranslator(app_commands.Translator):
    """Slash command descriptions in the language of each person's Discord app."""

    async def translate(
        self,
        string: app_commands.locale_str,
        locale: discord.Locale,
        context: app_commands.TranslationContextTypes,
    ) -> str | None:
        code = _DISCORD_LOCALES.get(locale)
        if code is None:
            return None
        text = translate(string.message, code)
        return text if text != string.message else None


class MusicTree(app_commands.CommandTree):
    async def on_error(
        self, interaction: discord.Interaction, error: app_commands.AppCommandError
    ) -> None:
        cause = error.original if isinstance(error, app_commands.CommandInvokeError) else error
        if isinstance(cause, MusicError):
            text = str(cause)
        elif isinstance(cause, app_commands.NoPrivateMessage):
            text = t("This command only works on a server.")
        else:
            name = interaction.command.qualified_name if interaction.command else "?"
            log.error("Unhandled error in /%s", name, exc_info=cause)
            text = t("Something went wrong. See the bot logs for details.")
        await ui.respond(interaction, f"⚠️ {text}", ephemeral=True)


class MusicBot(commands.Bot):
    def __init__(
        self, settings: Settings, *, control: Control | None = None, supervised: bool = False
    ) -> None:
        super().__init__(
            command_prefix=commands.when_mentioned,  # only slash commands are used
            intents=discord.Intents.default(),
            tree_cls=MusicTree,
            help_command=None,
            # Track titles end up in messages: never let them ping anyone.
            allowed_mentions=discord.AllowedMentions.none(),
            activity=presence(settings),
        )
        self.settings = settings
        self.resolver = TrackResolver(settings)
        self.ffmpeg_path = settings.ffmpeg_path or imageio_ffmpeg.get_ffmpeg_exe()
        self.control = control or Control(settings.log_dir)
        # What the process should exit with once the bot has closed.
        self.exit_code = EXIT_OK
        # Only the control window can start the bot again, so only then is a self-restart safe.
        self.restart_after: float | None = (
            settings.update_interval_hours * 3600.0
            if supervised and settings.update_interval_hours
            else None
        )
        self._maintenance_task: asyncio.Task[None] | None = None
        # Requests from the window on this computer (play a link, pause, next, previous).
        self.mailbox = Mailbox(settings.log_dir)
        self._remote_task: asyncio.Task[None] | None = None
        self._remote_requests: set[asyncio.Task[None]] = set()

    async def on_message(self, message: discord.Message, /) -> None:
        """No text commands: links in messages are the cog's (see MusicCog.on_message)."""

    async def setup_hook(self) -> None:
        log.info("%s", version.installed(Path.cwd()).log_line())
        log.info(
            "discord.py %s, davey %s, PyNaCl %s",
            discord.__version__,
            voice.library_version("davey"),
            voice.library_version("PyNaCl"),
        )
        if problem := voice.dave_problem():
            log.error("Voice: %s", problem)
        if not self.settings.chat_messages:
            log.info("Chat posts are off (CHAT_MESSAGES): the bot writes nothing in text chats")
        await self.tree.set_translator(CatalogTranslator())
        await self.add_cog(MusicCog(self))
        synced = await self.tree.sync()
        log.info("Slash commands synced: %d", len(synced))
        self._maintenance_task = asyncio.create_task(self.maintenance(), name="maintenance")
        self._remote_task = asyncio.create_task(self.remote_loop(), name="remote")

    async def maintenance(self, *, poll_interval: float = 1.0) -> None:
        """Stop when the window asks to, and restart now and then to pick up a fresh yt-dlp."""
        started = time.monotonic()
        while True:
            await asyncio.sleep(poll_interval)
            if self.is_closed():
                return
            if self.control.stop.consume():
                log.info("Stop requested from the control window, shutting down")
                break
            overdue = (
                self.restart_after is not None and time.monotonic() - started >= self.restart_after
            )
            if overdue and not self.voice_clients:  # never interrupt music
                log.info("Restarting to update yt-dlp")
                self.exit_code = EXIT_RESTART
                break
        await self.close()

    async def remote_loop(self, *, poll_interval: float = 0.4) -> None:
        """Answer the window's requests and keep it informed about what plays."""
        self.mailbox.clear()
        last_state: RemoteState | None = None
        last_written = 0.0
        try:
            while not self.is_closed():
                await asyncio.sleep(poll_interval)
                cog = self.get_cog(MusicCog.__cog_name__)
                if not self.is_ready() or not isinstance(cog, MusicCog):
                    continue
                for request in self.mailbox.take_requests():
                    task = asyncio.create_task(self.answer_remote(cog, request))
                    self._remote_requests.add(task)
                    task.add_done_callback(self._remote_requests.discard)
                state = cog.remote_state()
                unchanged = last_state is not None and _same_state(state, last_state)
                if not unchanged or time.monotonic() - last_written >= STATE_REFRESH_SECONDS:
                    with contextlib.suppress(OSError):
                        self.mailbox.write_state(state)
                    last_state, last_written = state, time.monotonic()
        finally:
            self.mailbox.clear()

    async def answer_remote(self, cog: MusicCog, request: RemoteRequest) -> None:
        results: tuple[TrackInfo, ...] = ()
        try:
            if request.action == "search":
                text, results = await cog.remote_search(request)
            elif request.action == "queue":
                text, results = cog.remote_queue()
            else:
                text = await cog.handle_remote(request)
            ok = True
        except MusicError as e:
            text, ok = str(e), False
        except Exception:
            log.exception("Request from the window failed: %s", request.action)
            text, ok = t("Something went wrong. See the bot logs for details."), False
        with contextlib.suppress(OSError):
            self.mailbox.reply(RemoteReply(request.id, ok, text, results))

    async def on_ready(self) -> None:
        if self.user is None:
            return
        log.info("Logged in as %s, servers: %d", self.user, len(self.guilds))
        log.info("Invite link: %s", invite_url(self.user.id))
