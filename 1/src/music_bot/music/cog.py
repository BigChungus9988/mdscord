"""Slash commands and voice events."""

import asyncio
import logging
import math
import re
import time
from collections import defaultdict
from typing import TYPE_CHECKING

import discord
from discord import app_commands
from discord.ext import commands

from ..core.i18n import t
from ..host.remote import (
    QUEUE_LIMIT,
    RemoteRequest,
    RemoteState,
    TrackInfo,
    VoiceChannelInfo,
    sort_channels,
)
from . import ui
from .errors import MusicError
from .player import GuildPlayer, LoopMode
from .sources import is_url
from .tracks import REMOTE_REQUESTER, Track

if TYPE_CHECKING:
    from .bot import MusicBot

log = logging.getLogger(__name__)

_NOTHING_PLAYING = "Nothing is playing right now."
_NO_PREVIOUS = "There is no previous track yet."
_TRACK_GONE = "That track is no longer in the queue."

# Links sent to the bot in a direct message, or on a server with the bot mentioned.
_LINK_RE = re.compile(r"<?(https?://[^\s<>]+)>?", re.IGNORECASE)
# A message adds at most this many links (a playlist link counts as one).
LINKS_PER_MESSAGE = 5
# The bot's answer in the chat when chat posts are off: a reaction on the message.
QUEUED_REACTION = "🎶"
FAILED_REACTION = "⚠️"


def find_links(text: str) -> list[str]:
    """The web links in a chat message, without <>, formatting and trailing punctuation."""
    links: list[str] = []
    for match in _LINK_RE.finditer(text):
        # Also the marks of Discord's **bold**, ||spoiler||, ~~strike~~ and `code` after it.
        link = match.group(1).rstrip(".,;:!?)]}'\"*|~`")
        if is_url(link) and link not in links:
            links.append(link)
    return links[:LINKS_PER_MESSAGE]


def sign(tracks: list[Track], name: str) -> list[Track]:
    """Mark who added these tracks, for the window's queue and history."""
    for track in tracks:
        track.added_by = name
    return tracks


def track_info(track: Track) -> TrackInfo:
    return TrackInfo(
        id=track.id,
        title=track.title,
        url=track.url,
        duration=int(track.duration or 0),
        uploader=track.uploader or "",
        thumbnail=track.thumbnail or "",
        is_live=track.is_live,
        added_by=track.added_by,
    )


def _finite(value: float, default: float = 0.0) -> float:
    return value if math.isfinite(value) else default


class MusicCog(commands.Cog):
    def __init__(self, bot: MusicBot) -> None:
        self.bot = bot
        self.players: dict[int, GuildPlayer] = {}
        self._connect_locks: defaultdict[int, asyncio.Lock] = defaultdict(asyncio.Lock)
        # The volume set from the window; a new player starts with it.
        self.volume = 1.0

    async def cog_unload(self) -> None:
        players = list(self.players.values())
        await asyncio.gather(*(player.close() for player in players), return_exceptions=True)

    # ----- helpers -----

    @property
    def _quiet(self) -> bool:
        """Chat posts are off: only the person who typed a command sees its answer."""
        return not self.bot.settings.chat_messages

    async def _reply(self, interaction: discord.Interaction, content: str) -> None:
        await ui.respond(interaction, content, ephemeral=self._quiet)

    @staticmethod
    def _member(interaction: discord.Interaction) -> discord.Member:
        if not isinstance(interaction.user, discord.Member):
            raise MusicError(t("This command only works on a server."))
        return interaction.user

    def _player(self, interaction: discord.Interaction, *, listener: bool = True) -> GuildPlayer:
        """The guild's player; with listener=True the user must be in the bot's voice channel."""
        player = self.players.get(interaction.guild_id or 0)
        if player is None or player.closed:
            raise MusicError(t("The bot is not in a voice channel. Start music with /play."))
        if listener and not player.can_control(interaction.user):
            raise MusicError(
                t("Join {mention} to control the music.", mention=player.voice.channel.mention)
            )
        return player

    def _forget(self, player: GuildPlayer) -> None:
        if self.players.get(player.guild.id) is player:
            del self.players[player.guild.id]

    @staticmethod
    def _check_permissions(guild: discord.Guild, channel: discord.VoiceChannel) -> None:
        permissions = channel.permissions_for(guild.me)
        if not (permissions.connect and permissions.speak):
            raise MusicError(
                t(
                    "The bot needs the Connect and Speak permissions in {mention}.",
                    mention=channel.mention,
                )
            )

    async def _connect(self, guild: discord.Guild, channel: discord.VoiceChannel) -> GuildPlayer:
        async with self._connect_locks[guild.id]:
            player = self.players.get(guild.id)
            if player is not None and not player.closed:
                if player.voice.channel != channel:
                    if player.is_busy:
                        raise MusicError(
                            t(
                                "The bot is already playing in {mention}. Join it to add a track.",
                                mention=player.voice.channel.mention,
                            )
                        )
                    self._check_permissions(guild, channel)
                    await player.voice.move_to(channel)
                    # move_to gives up quietly after its timeout (a full channel, no rights)
                    # and leaves the bot where it was, so look where it really is.
                    if player.voice.channel != channel:
                        log.warning("Guild %s: could not move to channel %s", guild.id, channel.id)
                        raise MusicError(t("Could not join the voice channel, please try again."))
                return player

            self._check_permissions(guild, channel)
            if guild.voice_client is not None:  # left over from a crashed player
                await guild.voice_client.disconnect(force=True)
            try:
                voice = await channel.connect(timeout=20, reconnect=True, self_deaf=True)
            except (TimeoutError, discord.ClientException) as e:
                log.warning("Guild %s: cannot connect to voice: %s", guild.id, e)
                raise MusicError(t("Could not join the voice channel, please try again.")) from e

            player = GuildPlayer(
                voice=voice,
                resolver=self.bot.resolver,
                settings=self.bot.settings,
                ffmpeg=self.bot.ffmpeg_path,
                on_close=self._forget,
                volume=self.volume,
            )
            self.players[guild.id] = player
            return player

    @staticmethod
    def _enqueued_text(
        tracks: list[Track], added: int, *, started: bool, queue_size: int, playlist: bool = True
    ) -> str:
        """What was added. Several tracks come from a playlist, or (playlist=False) from
        several links in one message."""
        if len(tracks) == 1:
            track = tracks[0]
            line = f"**{ui.track_link(track)}** `{ui.track_length(track)}`"
            if started:
                return t("▶️ Playing {line}", line=line)
            return t("➕ Queued at position {queue_size}: {line}", queue_size=queue_size, line=line)
        if playlist:
            text = t("➕ Tracks added from the playlist: {added}", added=added)
        else:
            text = t("➕ Tracks added: {added}", added=added)
        if added < len(tracks):
            text += t(" ({value} more didn't fit: the queue is full)", value=len(tracks) - added)
        return text

    # ----- commands -----

    @app_commands.command(name="play", description="Play a track or playlist by name or link")
    @app_commands.describe(query="Track name or link: YouTube, SoundCloud, playlist…")
    @app_commands.guild_only()
    async def play(
        self, interaction: discord.Interaction, query: app_commands.Range[str, 1, 300]
    ) -> None:
        member = self._member(interaction)
        guild = member.guild
        channel = member.voice.channel if member.voice else None
        if channel is None:
            raise MusicError(t("Join a voice channel first."))
        if isinstance(channel, discord.StageChannel):
            raise MusicError(t("Stage channels are not supported, join a regular voice channel."))
        existing = self.players.get(guild.id)
        if existing is not None and existing.is_busy and existing.voice.channel != channel:
            raise MusicError(
                t(
                    "The bot is already playing in {mention}. Join it to add a track.",
                    mention=existing.voice.channel.mention,
                )
            )

        await interaction.response.defer(thinking=True, ephemeral=self._quiet)
        tracks = sign(await self.bot.resolver.search(query, requester_id=member.id), member.name)
        player = await self._connect(guild, channel)
        if isinstance(interaction.channel, discord.abc.Messageable):
            player.text_channel = interaction.channel

        started = not player.is_busy
        added = player.enqueue(tracks)
        if added == 0:
            raise MusicError(t("The queue is full. Listen to it or clear it with /stop."))
        await self._reply(
            interaction,
            self._enqueued_text(tracks, added, started=started, queue_size=len(player.queue)),
        )

    @app_commands.command(name="pause", description="Pause the music")
    @app_commands.guild_only()
    async def pause(self, interaction: discord.Interaction) -> None:
        player = self._player(interaction)
        if not player.pause():
            raise MusicError(t(_NOTHING_PLAYING))
        await self._reply(interaction, t("⏸️ Paused. Resume: /resume"))
        await player.refresh_now_playing()

    @app_commands.command(name="resume", description="Resume after a pause")
    @app_commands.guild_only()
    async def resume(self, interaction: discord.Interaction) -> None:
        player = self._player(interaction)
        if not player.resume():
            raise MusicError(t("The music is not paused."))
        await self._reply(interaction, t("▶️ Resuming."))
        await player.refresh_now_playing()

    @app_commands.command(name="skip", description="Skip the current track")
    @app_commands.guild_only()
    async def skip(self, interaction: discord.Interaction) -> None:
        player = self._player(interaction)
        track = player.skip()
        if track is None:
            raise MusicError(t(_NOTHING_PLAYING))
        await self._reply(interaction, t("⏭️ Skipping **{value}**", value=ui.md(track.title)))

    @app_commands.command(name="previous", description="Play the previous track again")
    @app_commands.guild_only()
    async def previous(self, interaction: discord.Interaction) -> None:
        player = self._player(interaction)
        track = player.previous()
        if track is None:
            raise MusicError(t(_NO_PREVIOUS))
        await self._reply(interaction, t("⏮️ Back to **{value}**", value=ui.md(track.title)))

    @app_commands.command(name="stop", description="Stop the music and clear the queue")
    @app_commands.guild_only()
    async def stop(self, interaction: discord.Interaction) -> None:
        player = self._player(interaction)
        player.stop()
        await self._reply(interaction, t("⏹️ Music stopped, queue cleared."))

    @app_commands.command(name="queue", description="Show the queue")
    @app_commands.describe(page="Page number")
    @app_commands.guild_only()
    async def queue(
        self, interaction: discord.Interaction, page: app_commands.Range[int, 1, 1000] = 1
    ) -> None:
        player = self._player(interaction, listener=False)
        await interaction.response.send_message(
            embed=ui.queue_embed(player, page), ephemeral=self._quiet
        )

    @app_commands.command(name="nowplaying", description="What is playing now")
    @app_commands.guild_only()
    async def nowplaying(self, interaction: discord.Interaction) -> None:
        player = self._player(interaction, listener=False)
        if player.current is None:
            raise MusicError(t(_NOTHING_PLAYING))
        await interaction.response.send_message(
            embed=ui.now_playing_embed(player, player.current), ephemeral=self._quiet
        )

    @app_commands.command(name="shuffle", description="Shuffle the queue")
    @app_commands.guild_only()
    async def shuffle(self, interaction: discord.Interaction) -> None:
        player = self._player(interaction)
        if len(player.queue) < 2:
            raise MusicError(t("Too few tracks in the queue to shuffle."))
        player.queue.shuffle()
        await self._reply(interaction, t("🔀 Queue shuffled."))

    @app_commands.command(name="remove", description="Remove a track from the queue")
    @app_commands.describe(position="Track number in /queue")
    @app_commands.guild_only()
    async def remove(
        self, interaction: discord.Interaction, position: app_commands.Range[int, 1, 10_000]
    ) -> None:
        player = self._player(interaction)
        try:
            track = player.queue.remove(position - 1)
        except IndexError:
            raise MusicError(
                t("There is no track number {position} in the queue.", position=position)
            ) from None
        await self._reply(
            interaction, t("🗑️ Removed from the queue: **{value}**", value=ui.md(track.title))
        )

    @app_commands.command(name="loop", description="Repeat the track or the whole queue")
    @app_commands.describe(mode="What to repeat")
    @app_commands.choices(
        mode=[
            app_commands.Choice(
                name=app_commands.locale_str("Repeat off"), value=LoopMode.OFF.value
            ),
            app_commands.Choice(
                name=app_commands.locale_str("Repeat the track"), value=LoopMode.TRACK.value
            ),
            app_commands.Choice(
                name=app_commands.locale_str("Repeat the queue"), value=LoopMode.QUEUE.value
            ),
        ]
    )
    @app_commands.guild_only()
    async def loop(self, interaction: discord.Interaction, mode: app_commands.Choice[str]) -> None:
        player = self._player(interaction)
        player.loop_mode = LoopMode(mode.value)
        await self._reply(interaction, t("🔁 Repeat: {label}", label=player.loop_mode.label))
        await player.refresh_now_playing()

    @app_commands.command(name="volume", description="Show or change the volume")
    @app_commands.describe(percent="The new volume, from 0 to 100")
    @app_commands.guild_only()
    async def volume_command(  # not "volume": that is the volume kept for a new player
        self,
        interaction: discord.Interaction,
        percent: app_commands.Range[int, 0, 100] | None = None,
    ) -> None:
        if percent is None:
            player = self._player(interaction, listener=False)
            await self._reply(
                interaction, t("🔊 Volume: {percent}%", percent=round(player.volume * 100))
            )
            return
        player = self._player(interaction)
        self.volume = player.set_volume(percent / 100)  # the window's slider follows it
        await self._reply(interaction, t("🔊 Volume: {percent}%", percent=percent))

    @app_commands.command(name="leave", description="Make the bot leave the voice channel")
    @app_commands.guild_only()
    async def leave(self, interaction: discord.Interaction) -> None:
        player = self._player(interaction)
        await self._reply(interaction, t("👋 The bot is leaving the voice channel."))
        await player.close()

    # ----- requests from the window on this computer -----

    def active_player(self) -> GuildPlayer | None:
        """The player that is in a voice channel (the bot is meant for one server)."""
        return next((player for player in self.players.values() if not player.closed), None)

    def remote_state(self) -> RemoteState:
        """What the window shows: what plays, and where the bot could go."""
        channels: list[VoiceChannelInfo] = []
        for guild in self.bot.guilds:
            for channel in guild.voice_channels:
                permissions = channel.permissions_for(guild.me)
                if not (permissions.view_channel and permissions.connect and permissions.speak):
                    continue
                listeners = sum(1 for member in channel.members if not member.bot)
                channels.append(VoiceChannelInfo(channel.id, channel.name, guild.name, listeners))
        player = self.active_player()
        current = player.current if player is not None else None
        voice_channel = player.voice.channel if player is not None else None
        return RemoteState(
            updated=time.time(),
            in_voice=player is not None,
            channel=getattr(voice_channel, "name", "") or "",
            now_playing=current.title if current is not None else "",
            paused=player is not None and player.paused,
            has_previous=player is not None and player.has_previous,
            queued=len(player.queue) if player is not None else 0,
            channels=tuple(sort_channels(channels)),
            current=track_info(current) if current is not None else None,
            position=round(player.position, 1) if player is not None else 0.0,
            moving=player is not None and player.position_moving,
            problem=player.last_problem[1] if player is not None and player.last_problem else "",
            problem_at=player.last_problem[0]
            if player is not None and player.last_problem
            else 0.0,
            can_seek=player is not None and player.can_seek(),
            loop=player.loop_mode.value if player is not None else LoopMode.OFF.value,
            volume=round((player.volume if player is not None else self.volume) * 100),
            queue=tuple(track_info(track) for track in player.queue.snapshot()[:QUEUE_LIMIT])
            if player is not None
            else (),
        )

    async def handle_remote(self, request: RemoteRequest) -> str:
        """Do what the window asked; the answer is a short line for the window."""
        if request.action in ("play_now", "enqueue"):
            return await self._remote_play(request)
        if request.action == "search":
            text, _ = await self.remote_search(request)
            return text
        player = self.active_player()
        if request.action == "volume":
            percent = _finite(request.value, self.volume * 100)
            self.volume = max(0.0, min(percent, 100.0)) / 100
            if player is not None:
                player.set_volume(self.volume)
            return t("Volume: {percent}%", percent=round(self.volume * 100))
        if player is None:
            raise MusicError(t("The bot is not in a voice channel."))
        if request.action in ("move", "remove"):
            index = player.queue.find(request.track, request.index)
            if index < 0:
                raise MusicError(t(_TRACK_GONE))
            if request.action == "remove":
                track = player.queue.remove(index)
                return t("Removed from the queue: {title}", title=track.title)
            to = int(_finite(request.value, index))
            track = player.queue.move(index, to)
            return t(
                "Moved to position {position}: {title}",
                position=player.queue.find(track.id, to) + 1,
                title=track.title,
            )
        if request.action == "loop":
            try:
                player.loop_mode = LoopMode(request.query)
            except ValueError:
                raise MusicError(t("Unknown repeat mode.")) from None
            await player.refresh_now_playing()
            return t("Repeat: {label}", label=player.loop_mode.label)
        if request.action == "clear":
            count = player.queue.clear()
            if not count:
                raise MusicError(t("The queue is already empty."))
            return t("Queue cleared, tracks removed: {count}", count=count)
        if request.action == "shuffle":
            if len(player.queue) < 2:
                raise MusicError(t("Too few tracks in the queue to shuffle."))
            player.queue.shuffle()
            return t("Queue shuffled.")
        if request.action == "seek":
            if not player.seek(_finite(request.value)):
                raise MusicError(t("This track can't be rewound."))
            return t("Jumped to {time}.", time=ui.format_duration(int(_finite(request.value))))
        if request.action == "toggle_pause":
            paused = player.toggle_pause()
            if paused is None:
                raise MusicError(t(_NOTHING_PLAYING))
            await player.refresh_now_playing()
            return t("Paused.") if paused else t("Playing again.")
        if request.action == "next":
            track = player.skip()
            if track is None:
                raise MusicError(t(_NOTHING_PLAYING))
            return t("Skipped: {title}", title=track.title)
        track = player.previous()
        if track is None:
            raise MusicError(t(_NO_PREVIOUS))
        return t("Back to: {title}", title=track.title)

    def remote_queue(self) -> tuple[str, tuple[TrackInfo, ...]]:
        """The current track and every track after it, for a playlist saved in the window."""
        player = self.active_player()
        if player is None:
            return "", ()
        current = [player.current] if player.current is not None else []
        tracks = tuple(track_info(track) for track in [*current, *player.queue.snapshot()])
        return "", tracks

    async def remote_search(self, request: RemoteRequest) -> tuple[str, tuple[TrackInfo, ...]]:
        """A few search results for the window to choose from."""
        query = request.query.strip()
        if not query:
            raise MusicError(t("Type a song name to search."))
        tracks = await self.bot.resolver.find_options(query, requester_id=REMOTE_REQUESTER)
        return t("Found: {count}", count=len(tracks)), tuple(map(track_info, tracks))

    async def _remote_tracks(self, request: RemoteRequest) -> list[Track]:
        """What to play: the tracks the window sent, or what the query finds."""
        if request.tracks:
            tracks = [
                Track(
                    title=info.title or info.url,
                    url=info.url,
                    requester_id=REMOTE_REQUESTER,
                    duration=info.duration or None,
                    uploader=info.uploader or None,
                    thumbnail=info.thumbnail or None,
                    is_live=info.is_live,
                    added_by=self._window_name,
                )
                for info in request.tracks
                if is_url(info.url)
            ]
            if not tracks:
                raise MusicError(t("These tracks have no links to play."))
            return tracks
        query = request.query.strip()
        if not query:
            raise MusicError(t("Paste a link or type a song name."))
        tracks = await self.bot.resolver.search(query, requester_id=REMOTE_REQUESTER)
        return sign(tracks, self._window_name)

    @property
    def _window_name(self) -> str:
        """Who adds from the window: the name typed in the program (empty until then)."""
        return self.bot.settings.display_host_name

    # ----- links in messages -----

    async def queue_from_message(self, message: discord.Message) -> str | None:
        """Queue the links in a direct message, or in a server message that mentions the bot.

        None when the message is not for the bot; otherwise what happened, for the log.
        """
        me = self.bot.user
        if (
            me is None
            or message.author.bot
            or not self.bot.settings.message_links
            or not (message.guild is None or self._mentions_me(message, me))
        ):
            return None
        links = find_links(message.content)
        if not links:
            return None
        player, channel = self._target_for(message)
        tracks: list[Track] = []
        problems: list[MusicError] = []
        for link in links:
            try:
                tracks += await self.bot.resolver.search(link, requester_id=message.author.id)
            except MusicError as e:  # one bad link must not lose the others
                log.info("Link %s from %s not queued: %s", link, message.author.name, e)
                problems.append(e)
        if not tracks:
            raise problems[0]
        sign(tracks, message.author.name)
        # Finding the tracks takes a while: the player may have left meanwhile (the queue was
        # empty too long, everyone left). Look again, or the tracks go into a closed player.
        player, channel = self._target_for(message)
        if player is None:
            if channel is None:  # _target_for raises before this
                raise MusicError(t("Join a voice channel first."))
            player = await self._connect(channel.guild, channel)
            if message.guild is not None and player.text_channel is None:
                player.text_channel = message.channel  # where it was asked, as with /play
        started = not player.is_busy
        added = player.enqueue(tracks)
        if added == 0:
            raise MusicError(t("The queue is full. Listen to it or clear it with /stop."))
        playlist = len(links) == 1
        # The player's chat hears about it, unless the answer goes there anyway (the same chat).
        answered_there = message.guild is not None and player.text_channel == message.channel
        if not started and not answered_there:
            await player.announce(
                self._enqueued_text(
                    tracks, added, started=False, queue_size=len(player.queue), playlist=playlist
                )
            )
        if message.guild is None:  # a direct message: tell the sender where the tracks are
            return self._direct_answer(
                tracks, added, started=started, queue_size=len(player.queue), skipped=len(problems)
            )
        text = self._enqueued_text(
            tracks, added, started=started, queue_size=len(player.queue), playlist=playlist
        )
        if problems:
            text += "\n" + t(
                "⚠️ Links not added: {count}. {error}", count=len(problems), error=problems[0]
            )
        return text

    @staticmethod
    def _direct_answer(
        tracks: list[Track], added: int, *, started: bool, queue_size: int, skipped: int
    ) -> str:
        """The answer to links sent in a direct message: where in the queue they went.

        One track: its place (or that it plays now). Several: how many and which places.
        """
        first = queue_size - added + 1  # the queue's first track is the one that starts
        if added == 1:
            title = discord.utils.escape_markdown(tracks[0].title)
            if started:
                text = t("Playing now: {title}", title=title)
            else:
                text = t("Added at place {position}: {title}", position=first, title=title)
        elif started:
            text = t("Tracks added: {count}, the first one is playing now", count=added)
        else:
            text = t(
                "Tracks added: {count}, places {first}–{last}",
                count=added,
                first=first,
                last=queue_size,
            )
        if added < len(tracks):
            text += t(" ({value} more didn't fit: the queue is full)", value=len(tracks) - added)
        if skipped:
            text += t(", links skipped: {count}", count=skipped)
        return text

    @staticmethod
    def _mentions_me(message: discord.Message, me: discord.abc.User) -> bool:
        """The bot itself is mentioned (not @everyone), or its own role."""
        if any(user.id == me.id for user in message.mentions):
            return True
        own_role = message.guild.self_role if message.guild is not None else None
        return own_role is not None and own_role in message.role_mentions

    def _target_for(
        self, message: discord.Message
    ) -> tuple[GuildPlayer | None, discord.VoiceChannel | None]:
        """Where the links go: the bot's player, or the sender's voice channel to join.

        On a server: the bot's player there, else the sender's voice channel. In a direct
        message: the server where the sender is in a voice channel (the bot's player there, or
        that channel), else the one player that runs.
        """
        author_id = message.author.id
        if message.guild is not None:
            player = self.players.get(message.guild.id)
            if player is not None and not player.closed:
                return player, None
            voice = getattr(message.author, "voice", None)
            return None, self._joinable(voice.channel if voice is not None else None)
        for guild in self.bot.guilds:
            for channel in guild.voice_channels:
                if author_id in channel.voice_states:
                    player = self.players.get(guild.id)
                    if player is not None and not player.closed:
                        return player, None
                    return None, self._joinable(channel)
        running = [player for player in self.players.values() if not player.closed]
        if len(running) == 1:
            return running[0], None
        raise MusicError(t("Join a voice channel first."))

    @staticmethod
    def _joinable(channel: object) -> discord.VoiceChannel:
        if channel is None:
            raise MusicError(t("Join a voice channel first."))
        if not isinstance(channel, discord.VoiceChannel):
            raise MusicError(t("Stage channels are not supported, join a regular voice channel."))
        return channel

    async def _remote_play(self, request: RemoteRequest) -> str:
        if not request.tracks and not request.query.strip():
            raise MusicError(t("Paste a link or type a song name."))
        if self.active_player() is None and not isinstance(
            self.bot.get_channel(request.channel_id), discord.VoiceChannel
        ):
            raise MusicError(t("Pick a voice channel for the bot."))  # before searching in vain
        tracks = await self._remote_tracks(request)
        # Finding the tracks takes a while: the player may have left meanwhile. Look again, or
        # the tracks go into a closed player.
        player = self.active_player()
        if player is None:
            channel = self.bot.get_channel(request.channel_id)
            if not isinstance(channel, discord.VoiceChannel):
                raise MusicError(t("Pick a voice channel for the bot."))
            player = await self._connect(channel.guild, channel)
            can_write = channel.permissions_for(channel.guild.me).send_messages
            if player.text_channel is None and can_write:
                player.text_channel = channel  # the chat of the voice channel itself

        started = not player.is_busy
        play_now = request.action == "play_now"
        added = player.play_now(tracks) if play_now else player.enqueue(tracks)
        if added == 0:
            raise MusicError(t("The queue is full. Listen to it or clear it with /stop."))
        if not (play_now or started):
            await player.announce(
                self._enqueued_text(tracks, added, started=False, queue_size=len(player.queue))
            )
        if len(tracks) > 1:
            if play_now:
                return t("Playing the playlist, tracks: {added}", added=added)
            return t("Tracks added from the playlist: {added}", added=added)
        if play_now or started:
            return t("Playing: {title}", title=tracks[0].title)
        return t(
            "Added to the queue at position {position}: {title}",
            position=len(player.queue),
            title=tracks[0].title,
        )

    # ----- events -----

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        try:
            done = await self.queue_from_message(message)
        except MusicError as e:
            log.info("Link from %s not queued: %s", message.author.name, e)
            await self._answer(message, f"⚠️ {e}", FAILED_REACTION)
            return
        except Exception:
            log.exception("Link from %s failed", message.author.name)
            await self._answer(
                message, t("Something went wrong. See the bot logs for details."), FAILED_REACTION
            )
            return
        if done is not None:
            where = "a direct message" if message.guild is None else "a mention"
            log.info("Queued from %s by %s: %s", where, message.author.name, done)
            await self._answer(message, done, QUEUED_REACTION)

    async def _answer(self, message: discord.Message, text: str, reaction: str) -> None:
        """A reply in a direct message or with chat posts on; otherwise only a reaction, so the
        bot writes nothing on servers."""
        try:
            if message.guild is None or self.bot.settings.chat_messages:
                await message.reply(text, mention_author=False, suppress_embeds=True)
            else:
                await message.add_reaction(reaction)
        except discord.HTTPException as e:
            log.info("Could not answer %s: %s", message.author.name, e)

    @commands.Cog.listener()
    async def on_voice_state_update(
        self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState
    ) -> None:
        player = self.players.get(member.guild.id)
        if player is None:
            return
        if self.bot.user is not None and member.id == self.bot.user.id:
            if after.channel is None:
                # Kicked, or discord.py reconnecting after a voice server error: the player
                # waits a little to see which (closing here broke every such reconnect).
                player.on_voice_lost()
            else:
                player.on_voice_members_changed()  # moved to another channel
            return
        channel = player.voice.channel
        # (with no channel of its own for a moment, someone joining from nowhere is no news)
        if channel is not None and channel in (before.channel, after.channel):
            player.on_voice_members_changed()
