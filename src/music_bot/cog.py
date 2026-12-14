"""Slash commands and voice events."""

import asyncio
import logging
import math
import time
from collections import defaultdict
from typing import TYPE_CHECKING

import discord
from discord import app_commands
from discord.ext import commands

from . import ui
from .errors import MusicError
from .i18n import t
from .player import GuildPlayer, LoopMode
from .remote import (
    QUEUE_LIMIT,
    RemoteRequest,
    RemoteState,
    TrackInfo,
    VoiceChannelInfo,
    sort_channels,
)
from .sources import is_url
from .tracks import REMOTE_REQUESTER, Track

if TYPE_CHECKING:
    from .bot import MusicBot

log = logging.getLogger(__name__)

_NOTHING_PLAYING = "Nothing is playing right now."
_NO_PREVIOUS = "There is no previous track yet."
_TRACK_GONE = "That track is no longer in the queue."


def track_info(track: Track) -> TrackInfo:
    return TrackInfo(
        id=track.id,
        title=track.title,
        url=track.url,
        duration=int(track.duration or 0),
        uploader=track.uploader or "",
        thumbnail=track.thumbnail or "",
        is_live=track.is_live,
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
    def _enqueued_text(tracks: list[Track], added: int, *, started: bool, queue_size: int) -> str:
        if len(tracks) == 1:
            track = tracks[0]
            line = f"**{ui.track_link(track)}** `{ui.track_length(track)}`"
            if started:
                return t("▶️ Playing {line}", line=line)
            return t("➕ Queued at position {queue_size}: {line}", queue_size=queue_size, line=line)
        text = t("➕ Tracks added from the playlist: {added}", added=added)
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
        tracks = await self.bot.resolver.search(query, requester_id=member.id)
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
            can_seek=player is not None and player.can_seek(),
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
        return await self.bot.resolver.search(query, requester_id=REMOTE_REQUESTER)

    async def _remote_play(self, request: RemoteRequest) -> str:
        if not request.tracks and not request.query.strip():
            raise MusicError(t("Paste a link or type a song name."))
        player = self.active_player()
        if player is None:
            channel = self.bot.get_channel(request.channel_id)
            if not isinstance(channel, discord.VoiceChannel):
                raise MusicError(t("Pick a voice channel for the bot."))
            tracks = await self._remote_tracks(request)
            player = await self._connect(channel.guild, channel)
            can_write = channel.permissions_for(channel.guild.me).send_messages
            if player.text_channel is None and can_write:
                player.text_channel = channel  # the chat of the voice channel itself
        else:
            tracks = await self._remote_tracks(request)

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
    async def on_voice_state_update(
        self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState
    ) -> None:
        player = self.players.get(member.guild.id)
        if player is None:
            return
        if self.bot.user is not None and member.id == self.bot.user.id:
            if after.channel is None:
                await player.close()  # disconnected or kicked from the voice channel
            else:
                player.on_voice_members_changed()  # moved to another channel
            return
        if player.voice.channel in (before.channel, after.channel):
            player.on_voice_members_changed()
