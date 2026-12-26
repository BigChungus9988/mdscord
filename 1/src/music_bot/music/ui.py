"""Messages, embeds and buttons."""

import logging
import math
from typing import TYPE_CHECKING

import discord

from ..core.i18n import t
from .tracks import REMOTE_REQUESTER, Track

if TYPE_CHECKING:
    from .player import GuildPlayer

log = logging.getLogger(__name__)

EMBED_COLOR = discord.Color.blurple()
_NO_PREVIOUS = "There is no previous track yet."
QUEUE_PAGE_SIZE = 10


def format_duration(seconds: int | None) -> str:
    if seconds is None:
        return "?:??"
    hours, rest = divmod(max(0, int(seconds)), 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02}:{secs:02}" if hours else f"{minutes}:{secs:02}"


def track_length(track: Track) -> str:
    return t("🔴 live") if track.is_live else format_duration(track.duration)


def md(text: str, limit: int = 80) -> str:
    """Make arbitrary text safe for Discord markdown, including inside a link label."""
    if len(text) > limit:
        text = text[: limit - 1] + "…"
    return discord.utils.escape_markdown(text.replace("[", "(").replace("]", ")"))


def track_link(track: Track) -> str:
    url = track.url.replace(")", "%29").replace(" ", "%20")
    return f"[{md(track.title)}]({url})"


async def respond(
    interaction: discord.Interaction, content: str, *, ephemeral: bool = False
) -> None:
    """Answer an interaction whether or not it has already been answered or deferred."""
    try:
        if interaction.response.is_done():
            await interaction.followup.send(content, ephemeral=ephemeral, suppress_embeds=True)
        else:
            await interaction.response.send_message(
                content, ephemeral=ephemeral, suppress_embeds=True
            )
    except discord.HTTPException as e:
        log.warning("Cannot answer an interaction: %s", e)


def now_playing_embed(player: GuildPlayer, track: Track) -> discord.Embed:
    paused = player.voice.is_paused()
    embed = discord.Embed(
        title=t("⏸️ Paused") if paused else t("🎶 Now playing"),
        description=f"**{track_link(track)}**",
        color=EMBED_COLOR,
    )
    embed.add_field(name=t("Duration"), value=track_length(track))
    if track.uploader:
        embed.add_field(name=t("Author"), value=md(track.uploader, 60))
    if track.requester_id == REMOTE_REQUESTER:
        requester = (
            t("{host} (from the app)", host=player.host_name)
            if player.host_name
            else t("the app on the hosting computer")
        )
    else:
        requester = f"<@{track.requester_id}>"
    embed.add_field(name=t("Requested by"), value=requester)
    if track.thumbnail:
        embed.set_thumbnail(url=track.thumbnail)
    embed.set_footer(
        text=t(
            "In queue: {queue} · repeat: {label}",
            queue=len(player.queue),
            label=player.loop_mode.label,
        )
    )
    return embed


def queue_embed(player: GuildPlayer, page: int) -> discord.Embed:
    tracks = player.queue.snapshot()
    pages = max(1, math.ceil(len(tracks) / QUEUE_PAGE_SIZE))
    page = min(max(page, 1), pages)
    start = (page - 1) * QUEUE_PAGE_SIZE

    lines: list[str] = []
    if player.current is not None:
        lines.append(
            t(
                "**Now:** {current} `{current2}`\n",
                current=track_link(player.current),
                current2=track_length(player.current),
            )
        )
    lines.extend(
        f"`{number}.` {track_link(track)} `{track_length(track)}`"
        for number, track in enumerate(tracks[start : start + QUEUE_PAGE_SIZE], start=start + 1)
    )
    if not tracks:
        lines.append(t("Nothing next. Add tracks with /play."))

    total = sum(track.duration or 0 for track in tracks)
    embed = discord.Embed(title=t("📜 Queue"), description="\n".join(lines), color=EMBED_COLOR)
    embed.set_footer(
        text=t(
            "Page {page}/{pages} · tracks: {tracks} · total {total} · repeat: {label}",
            page=page,
            pages=pages,
            tracks=len(tracks),
            total=format_duration(total),
            label=player.loop_mode.label,
        )
    )
    return embed


class PlayerControls(discord.ui.View):
    """Buttons under the "now playing" message."""

    def __init__(self, player: GuildPlayer) -> None:
        super().__init__(timeout=None)
        self.player = player
        # Labels in the decorators are English; set them in the bot's language.
        self.previous_track.label = t("Previous")
        self.skip_track.label = t("Next")
        self.stop_music.label = t("Stop")
        self.sync()

    def sync(self) -> None:
        """Make the buttons match the player state."""
        self.previous_track.disabled = not self.player.has_previous
        paused = self.player.voice.is_paused()
        self.toggle_pause.emoji = "▶️" if paused else "⏸️"
        self.toggle_pause.label = t("Resume") if paused else t("Pause")

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if self.player.can_control(interaction.user):
            return True
        await interaction.response.send_message(
            t("You can control the music only from the same voice channel as the bot."),
            ephemeral=True,
        )
        return False

    @discord.ui.button(label="Previous", emoji="⏮️", style=discord.ButtonStyle.secondary)
    async def previous_track(
        self, interaction: discord.Interaction, _button: discord.ui.Button[PlayerControls]
    ) -> None:
        if self.player.previous() is None:
            await interaction.response.send_message(t(_NO_PREVIOUS), ephemeral=True)
            return
        await interaction.response.defer()

    @discord.ui.button(label="Pause", emoji="⏸️", style=discord.ButtonStyle.secondary)
    async def toggle_pause(
        self, interaction: discord.Interaction, _button: discord.ui.Button[PlayerControls]
    ) -> None:
        if not self.player.resume():
            self.player.pause()
        self.sync()
        track = self.player.current
        if track is None:
            await interaction.response.edit_message(view=self)
        else:
            await interaction.response.edit_message(
                embed=now_playing_embed(self.player, track), view=self
            )

    @discord.ui.button(label="Next", emoji="⏭️", style=discord.ButtonStyle.secondary)
    async def skip_track(
        self, interaction: discord.Interaction, _button: discord.ui.Button[PlayerControls]
    ) -> None:
        self.player.skip()
        await interaction.response.defer()

    @discord.ui.button(label="Stop", emoji="⏹️", style=discord.ButtonStyle.danger)
    async def stop_music(
        self, interaction: discord.Interaction, _button: discord.ui.Button[PlayerControls]
    ) -> None:
        self.player.stop()
        await interaction.response.send_message(
            t(
                "⏹️ Music stopped, queue cleared. Requested by {mention}.",
                mention=interaction.user.mention,
            ),
            ephemeral=not self.player.chat_messages,
        )
