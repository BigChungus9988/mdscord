"""Per-guild player: the queue, the playback loop and the voice connection lifecycle."""

import asyncio
import contextlib
import enum
import io
import logging
import math
import shlex
import time
from collections.abc import Awaitable, Buffer, Callable
from typing import IO, cast

import discord

from ..core.config import Settings
from ..core.i18n import t
from . import ui
from . import voice as voice_check
from .errors import TrackError
from .queue import QueueFullError, TrackQueue
from .sources import TrackResolver
from .tracks import StreamInfo, Track

log = logging.getLogger(__name__)
ffmpeg_log = logging.getLogger("music_bot.ffmpeg")

# A stream that dies this soon never really started (FFmpeg alone retries for about 6 seconds):
# it is worth trying again.
EARLY_FAILURE_SECONDS = 12.0
# A track whose sound stops this long or longer before its end was cut short (FFmpeg gave up
# on a dropped connection, or the link expired during a long pause): it goes on from there
# with a fresh link, this many times at most.
CUT_SHORT_SECONDS = 15.0
CUT_SHORT_RESUMES = 2
# YouTube sometimes opens a stream URL later than it promised: pause before trying it again.
RETRY_SAME_URL_DELAY = 3.0
# How long to wait for discord.py to restore a dropped voice connection. After a voice server
# error it pauses a little, then tries again with a 20-second limit per try.
VOICE_RECONNECT_WAIT = 60.0
# How long to wait for the voice encryption (DAVE) key after joining before playing anyway.
DAVE_READY_WAIT = 5.0
# Tell the chat why nothing plays when YouTube makes us wait this long or longer.
ANNOUNCE_WAIT_SECONDS = 5.0
# Without these FFmpeg drops long streams on the first network hiccup. Retrying on 403 gets
# past YouTube's start-up delay: the same URL is refused at first and accepted a second later.
_RECONNECT_OPTIONS = (
    "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5 -reconnect_on_http_error 403,5xx"
)


class LoopMode(enum.StrEnum):
    OFF = "off"
    TRACK = "track"
    QUEUE = "queue"

    @property
    def label(self) -> str:
        return t(_LOOP_LABELS[self])


_LOOP_LABELS = {LoopMode.OFF: "off", LoopMode.TRACK: "track", LoopMode.QUEUE: "queue"}


class _InterruptedError(Exception):
    """Skip, stop, previous or "play now" came while a track was still loading."""


class _FFmpegStderr(io.RawIOBase):
    """Receives FFmpeg's stderr from discord.py's reader thread and writes it to the log."""

    def writable(self) -> bool:
        return True

    def write(self, b: Buffer, /) -> int:
        data = bytes(b)
        if text := data.decode(errors="replace").strip():
            ffmpeg_log.warning("%s", text)
        return len(data)


def build_audio_source(
    stream: StreamInfo, ffmpeg: str, *, offset: float = 0.0, volume: float = 1.0
) -> discord.PCMVolumeTransformer[discord.FFmpegPCMAudio]:
    """FFmpeg decodes the stream; the volume can then change while it plays.

    `offset` starts playback that many seconds into the track (used to seek).
    """
    before = [_RECONNECT_OPTIONS]
    if offset > 0:
        before.append(f"-ss {offset:.1f}")
    if user_agent := stream.http_headers.get("User-Agent"):
        before.append(f"-user_agent {shlex.quote(user_agent)}")
    if referer := stream.http_headers.get("Referer"):
        before.append(f"-referer {shlex.quote(referer)}")
    source = discord.FFmpegPCMAudio(
        stream.url,
        executable=ffmpeg,
        before_options=" ".join(before),
        options="-vn",
        stderr=cast(IO[bytes], _FFmpegStderr()),
    )
    return discord.PCMVolumeTransformer(source, volume=volume)


class GuildPlayer:
    """Owns the voice connection and the queue of one guild."""

    def __init__(
        self,
        *,
        voice: discord.VoiceClient,
        resolver: TrackResolver,
        settings: Settings,
        ffmpeg: str,
        on_close: Callable[[GuildPlayer], None],
        volume: float = 1.0,
    ) -> None:
        self.voice = voice
        self.guild = voice.guild
        self.queue = TrackQueue(settings.max_queue_size)
        self.current: Track | None = None
        self.loop_mode = LoopMode.OFF
        self.text_channel: discord.abc.Messageable | None = None
        self._resolver = resolver
        self._settings = settings
        self._ffmpeg = ffmpeg
        self._on_close = on_close
        self._skip_requested = False
        self._stop_requested = False
        self._previous_requested = False
        self._seek_target: float | None = None
        # A seek (or a lost connection) restarts FFmpeg while paused: the new sound starts
        # paused too, not playing by itself.
        self._stay_paused = False
        # Set by skip, stop, previous and "play now": ends the waits while a track loads.
        self._interrupt = asyncio.Event()
        self.volume = max(0.0, min(volume, 1.0))
        self._source: object | None = None  # what is playing now, to change its volume
        # Where the current track is: playback started at _play_started (monotonic time)
        # from _position_base seconds; pauses are left out.
        self._position_base = 0.0
        self._play_started: float | None = None
        self._paused_at: float | None = None
        self._paused_total = 0.0
        # The clock stopped because the voice connection dropped (not because of a pause).
        self._voice_paused = False
        self._np_message: discord.Message | None = None
        # The last track that was skipped or cut short, and why: (time.time(), text). The
        # window shows it, since with chat posts off nobody else would hear of it.
        self.last_problem: tuple[float, str] | None = None
        self._np_view: ui.PlayerControls | None = None
        self._alone_task: asyncio.Task[None] | None = None
        self._prefetch_task: asyncio.Task[None] | None = None
        # Waits for discord.py to bring the voice connection back (see on_voice_lost).
        self._voice_watch: asyncio.Task[None] | None = None
        self._closed = False
        # Leaving has begun (a goodbye line may still be on its way): new tracks must not go
        # into a queue that nobody will play.
        self._leaving = False
        self._task = asyncio.create_task(self._run(), name=f"music-player:{self.guild.id}")

    # ----- state -----

    @property
    def closed(self) -> bool:
        """Closed, or closing: nothing new goes into this player."""
        return self._closed or self._leaving

    @property
    def is_busy(self) -> bool:
        """Something is playing or waiting in the queue."""
        return self.current is not None or len(self.queue) > 0

    @property
    def chat_messages(self) -> bool:
        """The bot may post in text chats (see Settings.chat_messages)."""
        return self._settings.chat_messages

    @property
    def host_name(self) -> str:
        """The name of the person whose computer plays, as they typed it; may be empty."""
        return self._settings.display_host_name

    def can_control(self, user: discord.abc.User) -> bool:
        """Only people in the bot's voice channel may control playback."""
        return (
            isinstance(user, discord.Member)
            and user.voice is not None
            and user.voice.channel == self.voice.channel
        )

    # ----- controls -----

    def enqueue(self, tracks: list[Track]) -> int:
        added = self.queue.add_many(tracks)
        if self.current is not None:
            self._schedule_prefetch()
        return added

    def play_now(self, tracks: list[Track]) -> int:
        """Start these tracks right away; what was playing goes to the played tracks."""
        added = self.queue.add_front(tracks)
        if added and self.current is not None:
            self._skip_requested = True
            self._interrupt.set()
            self.voice.stop()
        return added

    @property
    def has_previous(self) -> bool:
        return self.queue.has_history

    def previous(self) -> Track | None:
        """Play the last played track again; the current one goes back to the front of the queue."""
        track = self.queue.take_previous()
        while track is not None and track is self.current:
            track = self.queue.take_previous()  # an old entry of what plays now: further back
        if track is None:
            return None
        # With the queue on repeat, the played track is also waiting at the end of the queue:
        # move it to the front rather than having it twice.
        self.queue.discard(track)
        if self.current is not None:
            self.queue.discard(self.current)
            self.queue.put_front(self.current)
            self.queue.put_front(track)
            self._previous_requested = True
            self._interrupt.set()
            self.voice.stop()
        else:
            self.queue.put_front(track)
        return track

    def toggle_pause(self) -> bool | None:
        """Pause or resume; True if now paused, None if nothing is playing."""
        if self.pause():
            return True
        if self.resume():
            return False
        return None

    @property
    def paused(self) -> bool:
        return self.voice.is_paused()

    def pause(self) -> bool:
        if not self.voice.is_playing():
            return False
        self.voice.pause()
        if self._voice_paused:
            self._voice_paused = False  # the clock already stopped when the voice dropped
        else:
            self._paused_at = time.monotonic()
        return True

    def resume(self) -> bool:
        if not self.voice.is_paused():
            return False
        self.voice.resume()
        if self._paused_at is not None:
            self._paused_total += time.monotonic() - self._paused_at
            self._paused_at = None
        return True

    @property
    def position(self) -> float:
        """Seconds into the current track. While it loads, or restarts after a seek, it is
        where the sound will start (not the old place running on)."""
        if self.current is None:
            return 0.0
        if self._seek_target is not None:
            return self._seek_target
        if self._play_started is None:
            return self._position_base
        now = self._paused_at if self._paused_at is not None else time.monotonic()
        return max(0.0, self._position_base + now - self._play_started - self._paused_total)

    @property
    def position_moving(self) -> bool:
        """The position goes on with the clock: the sound plays (not loading, restarting after
        a seek or paused)."""
        return (
            self.current is not None
            and self._seek_target is None
            and self._play_started is not None
            and self._paused_at is None
        )

    def can_seek(self) -> bool:
        track = self.current
        return track is not None and not track.is_live and bool(track.duration)

    def seek(self, seconds: float) -> bool:
        """Jump to a point in the current track; False if it can't be rewound (e.g. live)."""
        track = self.current
        if track is None or not self.can_seek():
            return False
        limit = max(0.0, float(track.duration or 0) - 1.0)
        self._seek_target = max(0.0, min(float(seconds), limit))
        self._stay_paused = self._stay_paused or self.voice.is_paused()
        self.voice.stop()
        return True

    def set_volume(self, volume: float) -> float:
        """Set the volume, 0.0 to 1.0; it applies to what plays now too."""
        self.volume = max(0.0, min(float(volume), 1.0))
        if self._source is not None and hasattr(self._source, "volume"):
            cast(
                discord.PCMVolumeTransformer[discord.FFmpegPCMAudio], self._source
            ).volume = self.volume
        return self.volume

    def skip(self) -> Track | None:
        track = self.current
        if track is not None:
            self._skip_requested = True
            self._interrupt.set()
            self.voice.stop()
        return track

    def stop(self) -> None:
        self.queue.clear()
        if self.current is not None:
            self._stop_requested = True
            self._interrupt.set()
            self.voice.stop()

    async def refresh_now_playing(self) -> None:
        """Redraw the "now playing" message after a pause or a loop mode change."""
        if self._np_message is None or self._np_view is None or self.current is None:
            return
        self._np_view.sync()
        with contextlib.suppress(discord.HTTPException):
            await self._np_message.edit(
                embed=ui.now_playing_embed(self, self.current), view=self._np_view
            )

    def on_voice_members_changed(self) -> None:
        """Leave after a delay when no people are left in the voice channel."""
        channel = self.voice.channel
        if channel is None:
            # Out of the channel for a moment (discord.py reconnecting): nobody "left" it, and
            # on_voice_lost decides whether the bot comes back.
            return
        has_listeners = any(not member.bot for member in channel.members)
        if has_listeners:
            if self._alone_task is not None:
                self._alone_task.cancel()
                self._alone_task = None
        elif not self._settings.leave_when_alone:
            return  # turned off in the settings: the bot stays until /leave
        elif self._alone_task is None or self._alone_task.done():
            self._alone_task = asyncio.create_task(self._leave_when_alone())

    def on_voice_lost(self) -> None:
        """Discord says the bot is out of the voice channel.

        That is also how discord.py's own reconnect starts: after a voice server error (such
        as 4006) it leaves the channel and joins it again. So wait for that before leaving
        for good; a bot that was kicked or whose channel was deleted is let go at once.
        """
        if self._closed:
            return
        if self._play_started is not None and self._paused_at is None:
            # No sound goes out until the connection is back: stop the clock meanwhile.
            self._paused_at, self._voice_paused = time.monotonic(), True
        if self._voice_watch is None or self._voice_watch.done():
            self._voice_watch = asyncio.create_task(self._watch_voice())

    async def _watch_voice(self) -> None:
        log.info("Guild %s: out of the voice channel, waiting for a reconnect", self.guild.id)
        if not await self._wait_until_connected():
            log.warning("Guild %s: voice connection lost, closing the player", self.guild.id)
            await self.close()
            return
        log.info("Guild %s: voice reconnected, the music goes on", self.guild.id)
        self._restart_clock()

    def _restart_clock(self) -> None:
        if self._voice_paused and self._paused_at is not None:
            self._paused_total += time.monotonic() - self._paused_at
            self._paused_at = None
        self._voice_paused = False

    async def close(self, reason: str | None = None) -> None:
        """Stop playback, disconnect from voice and forget this player."""
        if self._closed:
            return
        self._leaving = True
        if self._alone_task is asyncio.current_task():
            self._alone_task = None  # closing from the alone timer: cleanup must not cancel it
        if reason:
            await self._announce(reason)
        if self._task is not asyncio.current_task():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                if (current := asyncio.current_task()) is not None and current.cancelling():
                    raise
        await self._cleanup()

    # ----- playback loop -----

    async def _run(self) -> None:
        try:
            while True:
                # With leaving on an empty queue turned off, the bot waits for the next track.
                idle_timeout = (
                    self._settings.idle_timeout if self._settings.leave_when_idle else None
                )
                try:
                    track = await asyncio.wait_for(self.queue.get(), timeout=idle_timeout)
                except TimeoutError:
                    self._leaving = True
                    await self._announce(
                        t(
                            "💤 The queue has been empty for a while, the bot is leaving the voice "
                            "channel."
                        )
                    )
                    return
                if not await self._wait_until_connected():
                    log.warning(
                        "Guild %s: voice connection lost, closing the player", self.guild.id
                    )
                    return
                await self._play(track)
        except Exception:
            log.exception("Guild %s: the player loop crashed", self.guild.id)
        finally:
            await self._cleanup()

    async def _wait_until_connected(self) -> bool:
        """discord.py reconnects voice by itself; give it a moment before giving up."""
        try:
            async with asyncio.timeout(VOICE_RECONNECT_WAIT):
                # discord.py has no awaitable "connected" signal, so poll.
                while not self.voice.is_connected():
                    if self._voice_gone():
                        return False
                    await asyncio.sleep(0.5)
        except TimeoutError:
            return False
        return True

    def _voice_gone(self) -> bool:
        """discord.py has let go of this voice connection for good (the bot was kicked, its
        channel was deleted): a reconnect keeps it, a final disconnect forgets it."""
        return self.guild.voice_client is not self.voice

    async def _play(self, track: Track) -> None:
        self.current = track
        self._skip_requested = self._stop_requested = self._previous_requested = False
        self._interrupt.clear()
        self._seek_target = None
        self._stay_paused = False
        self._play_started = None
        self._position_base = 0.0
        failed = False
        offset = 0.0
        resumes = 0
        try:
            attempt = 0
            while attempt < 3:
                attempt += 1
                try:
                    if attempt == 2:
                        # Same URL, a little later.
                        await self._unless_interrupted(asyncio.sleep(RETRY_SAME_URL_DELAY))
                    elif attempt == 3:
                        track.stream = None  # the URL itself must be bad: get a fresh one
                    stream = await self._unless_interrupted(self._resolver.resolve_stream(track))
                    await self._wait_until_available(stream)
                except TrackError as e:
                    self._note_problem(
                        t("Skipped “{title}”: {reason}", title=track.title, reason=e)
                    )
                    await self._announce(
                        t("⚠️ Skipping **{value}**: {e}", value=ui.md(track.title), e=e)
                    )
                    failed = True
                    break
                except _InterruptedError:
                    break
                if self._skip_requested or self._stop_requested or self._previous_requested:
                    break
                if self._seek_target is not None:
                    # Moved while the track was loading: start right there.
                    offset, self._seek_target = self._seek_target, None
                    self._position_base = offset

                started = time.monotonic()
                error = await self._stream(track, stream, offset)
                user_stopped = (
                    self._skip_requested or self._stop_requested or self._previous_requested
                )
                if not user_stopped and not self._closed and not self.voice.is_connected():
                    # The sound stopped because the voice connection dropped: discord.py gives
                    # up on the track when its reconnect takes long. Go on from the same place.
                    resume_at = self.position if self.can_seek() else 0.0
                    log.info(
                        "Guild %s: the voice connection dropped during %s at %.0f s",
                        self.guild.id,
                        track.url,
                        resume_at,
                    )
                    # paused by someone (not only by the drop): it comes back paused
                    self._stay_paused = self._paused_at is not None and not self._voice_paused
                    if not await self._wait_until_connected():
                        break  # the player closes: see _watch_voice and _run
                    offset = resume_at
                    self._play_started, self._position_base = None, offset
                    attempt = 0
                    continue
                if self._seek_target is not None and not user_stopped:
                    # Seeking restarts FFmpeg at the new point in the same track.
                    offset, self._seek_target = self._seek_target, None
                    # Until the new sound starts, the position stays at the new point.
                    self._play_started, self._position_base = None, offset
                    attempt = 0
                    continue
                if (
                    not user_stopped
                    and resumes < CUT_SHORT_RESUMES
                    and time.monotonic() - started >= EARLY_FAILURE_SECONDS
                    and self._cut_short(track)
                ):
                    resumes += 1
                    offset = self.position
                    log.warning(
                        "Guild %s: %s stopped at %.0f of %d s (%s), going on from there",
                        self.guild.id,
                        track.url,
                        offset,
                        track.duration or 0,
                        error or "the stream ended",
                    )
                    track.stream = None  # the old link may be what failed
                    self._play_started, self._position_base = None, offset
                    attempt = 0
                    continue
                if error is None:
                    break
                log.warning("Guild %s: playback of %s failed: %s", self.guild.id, track.url, error)
                stopped_by_user = (
                    self._skip_requested or self._stop_requested or self._previous_requested
                )
                if (
                    attempt < 3
                    and not stopped_by_user
                    and time.monotonic() - started < EARLY_FAILURE_SECONDS
                ):
                    if attempt == 2:
                        offset = 0.0  # a fresh URL: start the track over
                    continue
                failed = True
                self._note_problem(
                    t("Could not finish “{title}”: playback error.", title=track.title)
                )
                await self._announce(
                    t("⚠️ Could not finish **{value}**: playback error.", value=ui.md(track.title))
                )
                break
            repeats = self._repeats(track, failed=failed)
            # A track on repeat goes to the played tracks once, when it stops repeating:
            # otherwise "previous" would only bring back copies of what plays now.
            if not failed and not self._previous_requested and not repeats:
                self.queue.remember(track)
            self._requeue_if_looping(track, failed=failed)
        finally:
            await self._finish_now_playing()
            self.current = None
            self._source = None
            self._play_started = None

    def _cut_short(self, track: Track) -> bool:
        """The sound of a track with a known length stopped well before its end."""
        if not self.can_seek() or not track.duration:
            return False
        return self.position < track.duration - CUT_SHORT_SECONDS

    async def _unless_interrupted[T](self, awaitable: Awaitable[T]) -> T:
        """Await something while a track loads; skip, stop or previous end the wait at once."""
        work = asyncio.ensure_future(awaitable)
        interrupted = asyncio.ensure_future(self._interrupt.wait())
        try:
            await asyncio.wait({work, interrupted}, return_when=asyncio.FIRST_COMPLETED)
        finally:
            interrupted.cancel()
        if work.done():
            return work.result()
        work.cancel()  # yt-dlp may still finish in its thread; its answer is not needed
        with contextlib.suppress(asyncio.CancelledError, Exception):
            await work
        raise _InterruptedError

    async def _wait_until_available(self, stream: StreamInfo) -> None:
        """YouTube rejects a stream URL (HTTP 403) until its pre-roll ad would have finished."""
        delay = stream.seconds_until_available()
        if delay <= 0:
            return
        if delay >= ANNOUNCE_WAIT_SECONDS:
            await self._announce(
                t(
                    "⏳ YouTube delays the start of the track by {value} s (instead of ads).",
                    value=math.ceil(delay),
                )
            )
        await self._unless_interrupted(asyncio.sleep(delay + 0.5))

    async def _stream(
        self, track: Track, stream: StreamInfo, offset: float = 0.0
    ) -> Exception | None:
        """Play one stream to the end and return the playback error, if any."""
        await self._wait_for_encryption()
        if self._skip_requested or self._stop_requested or self._previous_requested:
            return None
        if self._seek_target is not None:
            # Moved while waiting for the voice encryption: start right there (the whole track
            # used to play from the old place first, and only then jump).
            offset, self._seek_target = self._seek_target, None
        try:
            source = build_audio_source(stream, self._ffmpeg, offset=offset, volume=self.volume)
        except discord.ClientException as e:  # e.g. the ffmpeg executable is missing
            return e

        loop = asyncio.get_running_loop()
        finished = asyncio.Event()
        errors: list[Exception] = []

        def after(error: Exception | None) -> None:  # runs in discord.py's audio thread
            if error is not None:
                errors.append(error)
            loop.call_soon_threadsafe(finished.set)

        try:
            self.voice.play(source, after=after)
        except discord.ClientException as e:
            source.cleanup()
            return e
        self._source = source
        self._position_base, self._play_started = offset, time.monotonic()
        self._paused_at, self._paused_total, self._voice_paused = None, 0.0, False
        if self._stay_paused:
            self._stay_paused = False
            self.voice.pause()
            self._paused_at = self._play_started
        if self._np_message is None:
            await self._send_now_playing(track)
        self._schedule_prefetch()
        await finished.wait()
        return errors[0] if errors else None

    async def _wait_for_encryption(self) -> None:
        """Right after joining, Discord and the bot agree on the DAVE key; sound sent before
        that is thrown away by the listeners' apps, so give it a moment."""
        if not voice_check.dave_ready(self.voice):
            with contextlib.suppress(TimeoutError, _InterruptedError):
                async with asyncio.timeout(DAVE_READY_WAIT):
                    while not voice_check.dave_ready(self.voice):
                        await self._unless_interrupted(asyncio.sleep(0.2))
        line = voice_check.describe(self.voice)
        if voice_check.dave_ready(self.voice):
            log.info("Guild %s: %s", self.guild.id, line)
        else:
            log.warning(
                "Guild %s: %s. Listeners will hear nothing until it is: see the voice check "
                "in the self-check.",
                self.guild.id,
                line,
            )

    def _repeats(self, track: Track, *, failed: bool) -> bool:
        """The track plays again right away (loop: track)."""
        return (
            self.loop_mode is LoopMode.TRACK
            and not failed
            and not self._stop_requested
            and not self._previous_requested
            and not self._skip_requested
            and not self._closed
        )

    def _requeue_if_looping(self, track: Track, *, failed: bool) -> None:
        if failed or self._stop_requested or self._previous_requested or self._closed:
            return
        if self._repeats(track, failed=failed):
            self.queue.put_front(track)
        elif self.loop_mode is LoopMode.QUEUE:
            with contextlib.suppress(QueueFullError):
                self.queue.add(track)

    def _schedule_prefetch(self) -> None:
        """Resolve the next track in the background so it starts without a pause."""
        upcoming = self.queue.peek()
        if upcoming is None or upcoming.has_fresh_stream():
            return
        if self._prefetch_task is not None and not self._prefetch_task.done():
            return
        self._prefetch_task = asyncio.create_task(self._prefetch(upcoming))

    async def _prefetch(self, track: Track) -> None:
        try:
            await self._resolver.resolve_stream(track)
        except TrackError:
            pass  # reported when the track comes up
        except Exception:
            log.exception("Guild %s: prefetch of %s failed", self.guild.id, track.url)

    # ----- chat messages -----

    async def announce(self, text: str) -> None:
        """Post a line in the player's text channel, if it has one."""
        await self._announce(text)

    def _note_problem(self, text: str) -> None:
        self.last_problem = (time.time(), text)

    async def _announce(self, text: str) -> None:
        if not self._settings.chat_messages:
            log.info("Guild %s: %s", self.guild.id, text)  # chat posts are off: the log only
            return
        if self.text_channel is None:
            return
        try:
            await self.text_channel.send(text, suppress_embeds=True)
        except discord.HTTPException as e:
            log.warning("Guild %s: cannot send a message: %s", self.guild.id, e)

    async def _send_now_playing(self, track: Track) -> None:
        if self.text_channel is None or not self._settings.chat_messages:
            return
        view = ui.PlayerControls(self)
        try:
            self._np_message = await self.text_channel.send(
                embed=ui.now_playing_embed(self, track), view=view
            )
        except discord.HTTPException as e:
            log.warning("Guild %s: cannot post the now-playing message: %s", self.guild.id, e)
            view.stop()
            return
        self._np_view = view

    async def _finish_now_playing(self) -> None:
        """Remove the buttons from the message of a track that has ended."""
        message, view = self._np_message, self._np_view
        self._np_message = self._np_view = None
        if view is not None:
            view.stop()
        if message is not None:
            with contextlib.suppress(discord.HTTPException):
                await message.edit(view=None)

    # ----- shutdown -----

    async def _leave_when_alone(self) -> None:
        await asyncio.sleep(self._settings.alone_timeout)
        await self.close(t("👋 Nobody is left in the voice channel, the bot is leaving."))

    async def _cleanup(self) -> None:
        if self._closed:
            return
        self._closed = True
        current = asyncio.current_task()
        for task in (self._alone_task, self._prefetch_task, self._voice_watch):
            if task is not None and task is not current:
                task.cancel()
        self.queue.clear()
        await self._finish_now_playing()
        try:
            await self.voice.disconnect(force=True)
        except Exception:
            log.debug("Guild %s: error while disconnecting", self.guild.id, exc_info=True)
        self._on_close(self)
