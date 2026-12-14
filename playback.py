"""The playback card: what plays, the queue, and a field for a link or a song name.

It talks to the bot running on this computer through the files in remote.py, so it works only
while this computer hosts the bot. Elsewhere it stays visible but disabled, with a hint.
"""

import time
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QSize, Qt, QTimer, Signal
from PySide6.QtGui import QDropEvent, QKeyEvent, QMouseEvent, QPixmap, QResizeEvent, QWheelEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QSizePolicy,
    QSlider,
    QStyle,
    QStyleOptionSlider,
    QVBoxLayout,
    QWidget,
)

from ..i18n import t
from ..remote import Action, Mailbox, RemoteReply, RemoteRequest, RemoteState, TrackInfo
from .covers import CoverLoader, is_web_address
from .widgets import Card, ResultLabel, button, label

# How often the card looks at what the bot reports, and how long it waits for an answer.
POLL_MS = 500
# Finding a playlist can take a while.
REPLY_TIMEOUT_SECONDS = 90.0
OTHER_HOST_HINT = (
    "This works on the computer that plays the music. From here, use /play in Discord."
)
COVER_SIZE = 72
# The queue list grows with the queue up to this many rows, then scrolls.
QUEUE_VISIBLE_ROWS = 8

_PLAY_ACTIONS = ("play_now", "enqueue", "search")
_CONTROL_ACTIONS = ("toggle_pause", "next", "previous")


def clock(seconds: float) -> str:
    """3:07, or 1:02:03 for an hour or more."""
    hours, rest = divmod(max(0, int(seconds)), 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02}:{secs:02}" if hours else f"{minutes}:{secs:02}"


def track_length(track: TrackInfo) -> str:
    if track.is_live:
        return t("Live")
    return clock(track.duration) if track.duration else ""


def detect_move(before: list[str], after: list[str]) -> tuple[int, int] | None:
    """Which row a drag moved, as (from, to), when `after` is `before` with one row moved."""
    if len(before) != len(after) or before == after or sorted(before) != sorted(after):
        return None
    first = next(i for i in range(len(before)) if before[i] != after[i])
    last = next(i for i in reversed(range(len(before))) if before[i] != after[i])
    if after[first] == before[last] and after[first + 1 : last + 1] == before[first:last]:
        return last, first  # moved up
    if after[last] == before[first] and after[first:last] == before[first + 1 : last + 1]:
        return first, last  # moved down
    return None


class ElidedLabel(QLabel):
    """One line of text that ends with … when it does not fit; the whole text is the tooltip."""

    def __init__(self, text: str = "", *, role: str | None = None) -> None:
        super().__init__()
        self._full = ""
        if role:
            self.setProperty("role", role)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.set_full_text(text)

    def full_text(self) -> str:
        return self._full

    def set_full_text(self, text: str) -> None:
        self._full = text
        self.setToolTip(text)
        self._elide()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._elide()

    def _elide(self) -> None:
        width = max(self.width(), 40)
        self.setText(self.fontMetrics().elidedText(self._full, Qt.TextElideMode.ElideRight, width))


class PickSlider(QSlider):
    """A slider that jumps to where it is clicked and reports the value once it is let go.

    The mouse wheel is left to the page around it, so scrolling never changes the value.
    """

    picked = Signal(int)
    _KEYS = (
        Qt.Key.Key_Left,
        Qt.Key.Key_Right,
        Qt.Key.Key_Up,
        Qt.Key.Key_Down,
        Qt.Key.Key_PageUp,
        Qt.Key.Key_PageDown,
        Qt.Key.Key_Home,
        Qt.Key.Key_End,
    )

    def __init__(self) -> None:
        super().__init__(Qt.Orientation.Horizontal)
        self._dragging = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    @property
    def dragging(self) -> bool:
        return self._dragging

    def show_value(self, value: int) -> None:
        """Set the value from outside, unless the user is moving the slider."""
        if not self._dragging:
            self.blockSignals(True)
            self.setValue(value)
            self.blockSignals(False)

    def value_at(self, x: float) -> int:
        option = QStyleOptionSlider()
        self.initStyleOption(option)
        style = self.style()
        groove = style.subControlRect(
            QStyle.ComplexControl.CC_Slider, option, QStyle.SubControl.SC_SliderGroove, self
        )
        handle = style.subControlRect(
            QStyle.ComplexControl.CC_Slider, option, QStyle.SubControl.SC_SliderHandle, self
        )
        span = max(1, groove.width() - handle.width())
        offset = round(x - groove.x() - handle.width() / 2)
        return QStyle.sliderValueFromPosition(
            self.minimum(), self.maximum(), max(0, min(offset, span)), span
        )

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton or not self.isEnabled():
            super().mousePressEvent(event)
            return
        self._dragging = True
        self.setValue(self.value_at(event.position().x()))
        event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if not self._dragging:
            super().mouseMoveEvent(event)
            return
        self.setValue(self.value_at(event.position().x()))
        event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if not self._dragging:
            super().mouseReleaseEvent(event)
            return
        self._dragging = False
        self.setValue(self.value_at(event.position().x()))
        event.accept()
        self.picked.emit(self.value())

    def wheelEvent(self, event: QWheelEvent) -> None:
        event.ignore()

    def keyReleaseEvent(self, event: QKeyEvent) -> None:
        super().keyReleaseEvent(event)
        if event.key() in self._KEYS and not event.isAutoRepeat():
            self.picked.emit(self.value())


class QueueRow(QWidget):
    """One track waiting in the queue: its number, title and length, and a remove button."""

    def __init__(self, number: int, track: TrackInfo) -> None:
        super().__init__()
        self.track = track
        row = QHBoxLayout(self)
        row.setContentsMargins(6, 3, 2, 3)
        row.setSpacing(8)
        grip = label("≡", role="muted", wrap=False)
        grip.setToolTip(t("Drag to reorder"))
        row.addWidget(grip)
        self.number = label(f"{number}.", role="muted", wrap=False)
        row.addWidget(self.number)
        self.title = ElidedLabel(track.title)
        row.addWidget(self.title, stretch=1)
        self.length = label(track_length(track), role="muted", wrap=False)
        row.addWidget(self.length)
        self.remove = button("×", kind="icon")
        self.remove.setToolTip(t("Remove from the queue"))
        row.addWidget(self.remove)


class QueueList(QListWidget):
    """The queue, reordered by dragging rows; `moved` says which row went where."""

    moved = Signal(int, int)

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("queue")
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

    def ids(self) -> list[str]:
        return [str(self.item(row).data(Qt.ItemDataRole.UserRole)) for row in range(self.count())]

    def dropEvent(self, event: QDropEvent) -> None:
        before = self.ids()
        super().dropEvent(event)
        change = detect_move(before, self.ids())
        if change is not None:
            self.moved.emit(*change)


@dataclass
class _Pending:
    action: Action
    sent: float
    from_field: bool = False  # a play request with the text of the field


class PlaybackPanel(Card):
    changed = Signal()  # what it shows changed: the tray menu follows it

    def __init__(self, runtime_dir: Path, covers: CoverLoader | None = None) -> None:
        super().__init__(t("Playback"))
        self.mailbox = Mailbox(runtime_dir)
        self.covers = covers or CoverLoader()
        self.covers.loaded.connect(self._cover_loaded)
        self._hosting_here = False
        self._hint = ""
        self._elsewhere = False  # the music plays on another computer
        self._state: RemoteState | None = None
        self._pending: dict[str, _Pending] = {}
        self._cover_url = ""
        self._seek_target: float | None = None
        self._queue: list[TrackInfo] = []  # what the queue list shows, in its order
        # After the bot changed the queue for us, its report from before that is out of date.
        self._queue_changed_at = 0.0
        self._results: tuple[TrackInfo, ...] = ()

        self.now_line = label(role="muted")
        self.body.addWidget(self.now_line)
        self._build_track_card()
        self._build_controls()
        self._build_search()
        self.result = ResultLabel()
        self.body.addWidget(self.result)
        self._build_queue()
        self._draw_queue()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self.poll)
        self._timer.start(POLL_MS)
        self._show()

    # ----- building -----

    def _build_track_card(self) -> None:
        self.track_card = QWidget()
        layout = QVBoxLayout(self.track_card)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        top = QHBoxLayout()
        top.setSpacing(12)
        self.cover = QLabel("♪")
        self.cover.setObjectName("cover")
        self.cover.setFixedSize(COVER_SIZE, COVER_SIZE)
        self.cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top.addWidget(self.cover)
        names = QVBoxLayout()
        names.setSpacing(2)
        names.addStretch(1)
        self.title = ElidedLabel(role="trackTitle")
        names.addWidget(self.title)
        self.uploader = ElidedLabel(role="muted")
        names.addWidget(self.uploader)
        names.addStretch(1)
        top.addLayout(names, stretch=1)
        layout.addLayout(top)

        progress = QHBoxLayout()
        progress.setSpacing(8)
        self.elapsed = label("0:00", role="muted", wrap=False)
        progress.addWidget(self.elapsed)
        self.seek = PickSlider()
        self.seek.setToolTip(t("Click or drag to jump in the track"))
        self.seek.valueChanged.connect(self._seek_dragged)
        self.seek.picked.connect(self._seek_picked)
        progress.addWidget(self.seek, stretch=1)
        self.total = label("0:00", role="muted", wrap=False)
        progress.addWidget(self.total)
        layout.addLayout(progress)
        self.body.addWidget(self.track_card)

    def _build_controls(self) -> None:
        controls = QHBoxLayout()
        controls.setSpacing(8)
        self.previous = button("⏮")
        self.previous.setToolTip(t("Previous"))
        self.previous.clicked.connect(lambda: self._send("previous"))
        self.pause = button("⏯")
        self.pause.setToolTip(t("Pause"))
        self.pause.clicked.connect(lambda: self._send("toggle_pause"))
        self.next = button("⏭")
        self.next.setToolTip(t("Next"))
        self.next.clicked.connect(lambda: self._send("next"))
        for widget in (self.previous, self.pause, self.next):
            widget.setMinimumHeight(36)
            controls.addWidget(widget)
        controls.addSpacing(10)
        speaker = label("🔊", wrap=False)
        speaker.setToolTip(t("Volume"))
        controls.addWidget(speaker)
        self.volume = PickSlider()
        self.volume.setRange(0, 100)
        self.volume.setValue(100)
        self.volume.setMinimumWidth(90)
        self.volume.setToolTip(t("Volume"))
        self.volume.valueChanged.connect(lambda value: self.volume_label.setText(f"{value}%"))
        self.volume.picked.connect(self._volume_picked)
        controls.addWidget(self.volume, stretch=1)
        self.volume_label = label("100%", role="muted", wrap=False)
        self.volume_label.setMinimumWidth(self.volume_label.fontMetrics().horizontalAdvance("100%"))
        controls.addWidget(self.volume_label)
        self.body.addLayout(controls)

    def _build_search(self) -> None:
        field_row = QHBoxLayout()
        self.query = QLineEdit()
        self.query.setPlaceholderText(t("Link to a track or playlist, or a song name"))
        self.query.setClearButtonEnabled(True)
        self.query.returnPressed.connect(self._enter_pressed)
        field_row.addWidget(self.query, stretch=1)
        self.search = button(t("Search"))
        self.search.setToolTip(t("Show a few matches to choose from"))
        self.search.clicked.connect(lambda: self._send("search"))
        field_row.addWidget(self.search)
        self.body.addLayout(field_row)

        channel_row = QHBoxLayout()
        self.channel_label = label(t("Voice channel:"), wrap=False)
        channel_row.addWidget(self.channel_label)
        self.channel = QComboBox()
        channel_row.addWidget(self.channel, stretch=1)
        self.body.addLayout(channel_row)

        actions = QHBoxLayout()
        self.play_now = button(t("Play now"), kind="primary")
        self.play_now.clicked.connect(lambda: self._send("play_now"))
        self.enqueue = button(t("Add to queue"))
        self.enqueue.clicked.connect(lambda: self._send("enqueue"))
        actions.addWidget(self.play_now)
        actions.addWidget(self.enqueue)
        actions.addStretch(1)
        self.body.addLayout(actions)

        self.results_box = QWidget()
        results = QVBoxLayout(self.results_box)
        results.setContentsMargins(0, 0, 0, 0)
        results.setSpacing(6)
        header = QHBoxLayout()
        header.addWidget(label(t("Pick a track:"), role="muted"), stretch=1)
        self.hide_results = button(t("Hide"), kind="link")
        self.hide_results.clicked.connect(lambda: self._set_results(()))
        header.addWidget(self.hide_results)
        results.addLayout(header)
        self.results_rows = QVBoxLayout()
        self.results_rows.setSpacing(4)
        results.addLayout(self.results_rows)
        self.results_box.hide()
        self.body.addWidget(self.results_box)

    def _build_queue(self) -> None:
        header = QHBoxLayout()
        header.addWidget(label(t("Up next"), role="cardTitle"), stretch=1)
        self.queue_count = label(role="muted", wrap=False)
        header.addWidget(self.queue_count)
        self.body.addLayout(header)
        self.queue_empty = label(t("The queue is empty."), role="muted")
        self.body.addWidget(self.queue_empty)
        self.queue_list = QueueList()
        self.queue_list.moved.connect(self._queue_moved)
        self.body.addWidget(self.queue_list)
        self.queue_more = label(role="muted")
        self.body.addWidget(self.queue_more)

    # ----- what the window tells the card -----

    def set_runtime_dir(self, runtime_dir: Path) -> None:
        if runtime_dir / "remote" != self.mailbox.folder:
            self.mailbox = Mailbox(runtime_dir)

    def set_hosting_here(
        self, hosting_here: bool, hint: str = "", *, elsewhere: bool = False
    ) -> None:
        """Whether the bot runs on this computer; otherwise why the card is disabled.

        `elsewhere`: the music plays on another computer that shares the token.
        """
        self._hosting_here, self._hint = hosting_here, hint
        self._elsewhere = elsewhere and not hosting_here
        if not hosting_here:
            self._state = None
            self._pending.clear()
            self._seek_target = None
            self._set_results(())
        self._show()

    @property
    def hosting_here(self) -> bool:
        return self._hosting_here

    def now_playing_text(self) -> str:
        """One line about the track, for places with no room for the card."""
        state = self._state
        if state is None:
            return ""
        title = state.current.title if state.current is not None else state.now_playing
        if not title:
            return t("Nothing is playing.")
        line = t("Paused: {title}") if state.paused else t("Now playing: {title}")
        return line.format(title=title)

    @property
    def can_play(self) -> bool:
        """Whether a track can be sent to the bot now."""
        return self._hosting_here and self._state is not None and not self._busy(_PLAY_ACTIONS)

    @property
    def current(self) -> TrackInfo | None:
        return self._state.current if self._hosting_here and self._state is not None else None

    def playing_tracks(self) -> list[TrackInfo]:
        """The current track and the queue the bot reports (its first QUEUE_LIMIT tracks)."""
        state = self._state
        if not self._hosting_here or state is None:
            return []
        return ([state.current] if state.current is not None else []) + list(state.queue)

    def playing_count(self) -> int:
        """How many tracks the bot has: the current one and the whole queue, not only its start."""
        state = self._state
        if not self._hosting_here or state is None:
            return 0
        return (1 if state.current is not None else 0) + state.queued

    def play_tracks(self, tracks: list[TrackInfo], *, now: bool) -> bool:
        """Send known tracks (history, a saved playlist): play them now or add them to the queue."""
        if not tracks:
            return False
        return self._send(
            "play_now" if now else "enqueue", query=tracks[0].url, tracks=tuple(tracks)
        )

    def send_gift(self, query: str) -> str | None:
        """Add the gift track to the queue; None if it was sent, otherwise why it can't be now."""
        if self._elsewhere:
            return t(
                "The music plays on another computer: open the gift there, or add the track "
                "with /play in Discord."
            )
        if not self._hosting_here or self._state is None:
            return t("Start the music first, then open the gift.")
        if self._busy(_PLAY_ACTIONS):
            return t("Wait a moment: the last track is still being added.")
        if not self._send("enqueue", query=query):
            return self.result.text() or t("Start the music first, then open the gift.")
        return None

    def control(self, action: Action) -> bool:
        """Pause or resume, next or previous, as the buttons do; False if it can't be now."""
        buttons = {"toggle_pause": self.pause, "next": self.next, "previous": self.previous}
        widget = buttons.get(action)
        if widget is None or not widget.isEnabled():
            return False
        return self._send(action)

    # ----- the bot -----

    def poll(self) -> None:
        if not self._hosting_here:
            return
        state = self.mailbox.read_state()
        changed = state != self._state
        self._state = state
        for request_id, pending in list(self._pending.items()):
            reply = self.mailbox.take_reply(request_id)
            if reply is not None:
                del self._pending[request_id]
                self._answered(pending, reply)
                changed = True
            elif time.monotonic() - pending.sent > REPLY_TIMEOUT_SECONDS:
                del self._pending[request_id]
                self.result.show_result("error", t("The bot did not answer. Try again."))
                changed = True
        if changed:
            self._show()
        else:
            self._show_progress()

    def _answered(self, pending: _Pending, reply: RemoteReply) -> None:
        if pending.action == "seek":
            self._seek_target = None
        if pending.action == "search" and reply.ok:
            self._set_results(reply.results)
            if not reply.results:
                self.result.show_result("error", t("Nothing found."))
            else:
                self.result.show_result("", "")
            return
        if pending.action in ("move", "remove") and reply.ok:
            self._queue_changed_at = time.time()
            return  # the list already shows it
        if pending.action == "volume" and reply.ok:
            return
        self.result.show_result("ok" if reply.ok else "error", reply.text)
        if reply.ok and pending.from_field:
            self.query.clear()
        if pending.action in ("move", "remove"):
            self._queue_changed_at = 0.0
            self._queue = []  # draw it again from what the bot reports

    def _enter_pressed(self) -> None:
        """Enter adds a link to the queue, and searches for a song name."""
        self._send("enqueue" if is_web_address(self.query.text().strip()) else "search")

    def _send(
        self,
        action: Action,
        *,
        query: str = "",
        track: str = "",
        index: int = 0,
        value: float = 0.0,
        tracks: tuple[TrackInfo, ...] = (),
    ) -> bool:
        state = self._state
        if not self._hosting_here or state is None:
            return False
        for group in (_PLAY_ACTIONS, _CONTROL_ACTIONS):
            if action in group and self._busy(group):
                return False  # one at a time: wait for the answer to the last one
        from_field = False
        channel_id = 0
        if action in _PLAY_ACTIONS and not query:
            query = self.query.text().strip()
            from_field = True
            if not query:
                text = (
                    t("Type a song name to search.")
                    if action == "search"
                    else t("Paste a link or type a song name.")
                )
                self.result.show_result("error", text)
                return False
        if action in ("play_now", "enqueue") and not state.in_voice:
            data = self.channel.currentData()
            if not isinstance(data, int):
                self.result.show_result("error", t("Pick a voice channel for the bot."))
                return False
            channel_id = data
        request = RemoteRequest(
            action, query, channel_id, track=track, index=index, value=value, tracks=tracks
        )
        try:
            request_id = self.mailbox.send(request)
        except OSError as error:
            self.result.show_result("error", t("Could not reach the bot: {error}", error=error))
            return False
        self._pending[request_id] = _Pending(action, time.monotonic(), from_field)
        if action == "search":
            self.result.show_result("busy", t("Searching…"))
        elif action in ("play_now", "enqueue"):
            self.result.show_result("busy", t("Looking for it…"))
        elif action in _CONTROL_ACTIONS:
            self.result.show_result("busy", t("Sending…"))
        self._show()
        return True

    def _busy(self, actions: tuple[str, ...]) -> bool:
        return any(pending.action in actions for pending in self._pending.values())

    # ----- the user's moves -----

    def _seek_dragged(self, value: int) -> None:
        if self.seek.dragging:
            self.elapsed.setText(clock(value))

    def _seek_picked(self, value: int) -> None:
        if self._send("seek", value=float(value)):
            self._seek_target = float(value)
        self._show_progress()

    def _volume_picked(self, value: int) -> None:
        self._send("volume", value=float(value))

    def _queue_moved(self, start: int, to: int) -> None:
        if not 0 <= start < len(self._queue):
            return
        track = self._queue.pop(start)
        self._queue.insert(to, track)
        self._send("move", track=track.id, index=start, value=float(to))
        # The dragged row loses its widget in the move; draw the list again.
        QTimer.singleShot(0, self._draw_queue)

    def _remove_from_queue(self, track: TrackInfo) -> None:
        index = next((i for i, item in enumerate(self._queue) if item.id == track.id), 0)
        if self._send("remove", track=track.id, index=index):
            self._queue = [item for item in self._queue if item.id != track.id]
            self._draw_queue()

    def _play_result(self, action: Action, track: TrackInfo) -> None:
        self._send(action, query=track.url)

    # ----- drawing -----

    def _show(self) -> None:
        state = self._state
        ready = self._hosting_here and state is not None
        current = state.current if state is not None else None
        playing = state is not None and bool(state.now_playing)
        paused = state is not None and state.paused

        if not self._hosting_here:
            self.now_line.setText(self._hint)
        elif state is None:
            self.now_line.setText(t("Waiting for the bot to come online…"))
        elif current is not None:
            line = t("Paused in {channel}") if paused else t("Now playing in {channel}")
            self.now_line.setText(line.format(channel=state.channel))
        elif state.now_playing:
            line = t("Paused: {title}") if paused else t("Now playing: {title}")
            self.now_line.setText(line.format(title=state.now_playing))
        elif state.in_voice:
            self.now_line.setText(
                t("Nothing is playing. The bot is in {channel}.", channel=state.channel)
            )
        else:
            self.now_line.setText(t("Nothing is playing."))

        self._show_track(current if ready else None)
        controls_busy = self._busy(_CONTROL_ACTIONS)
        self.pause.setText("▶" if playing and paused else "⏸")
        self.pause.setToolTip(t("Resume") if playing and paused else t("Pause"))
        self.pause.setEnabled(ready and playing and not controls_busy)
        self.next.setEnabled(ready and playing and not controls_busy)
        has_previous = state is not None and state.has_previous
        self.previous.setEnabled(ready and has_previous and not controls_busy)
        self.volume.setEnabled(ready)
        if state is not None and not self._busy(("volume",)):
            self.volume.show_value(state.volume)
            if not self.volume.dragging:
                self.volume_label.setText(f"{state.volume}%")

        play_busy = self._busy(_PLAY_ACTIONS)
        for widget in (self.query, self.search, self.play_now, self.enqueue):
            widget.setEnabled(ready and not play_busy)
        for row in range(self.results_rows.count()):
            item = self.results_rows.itemAt(row)
            widget = item.widget() if item is not None else None
            if widget is not None:
                widget.setEnabled(ready and not play_busy)

        pick_channel = ready and state is not None and not state.in_voice
        self.channel_label.setVisible(pick_channel)
        self.channel.setVisible(pick_channel)
        if pick_channel and state is not None:
            self._fill_channels(state)
        self._show_queue(state if ready else None)
        if not ready and not self._pending:
            self.result.show_result("", "")
        self.changed.emit()

    def _show_track(self, current: TrackInfo | None) -> None:
        self.track_card.setVisible(current is not None)
        if current is None:
            self._set_cover("")
            return
        if self.title.full_text() != current.title:
            self.title.set_full_text(current.title)
        if self.uploader.full_text() != current.uploader:
            self.uploader.set_full_text(current.uploader)
        self.uploader.setVisible(bool(current.uploader))
        self._set_cover(current.thumbnail)
        self._show_progress()

    def position(self) -> float:
        """Where the current track is now, by the bot's last report and the clock since."""
        state = self._state
        if state is None or state.current is None:
            return 0.0
        if self._seek_target is not None:
            return self._seek_target
        position = state.position
        if not state.paused:
            position += max(0.0, time.time() - state.updated)
        if state.current.duration:
            position = min(position, float(state.current.duration))
        return position

    def _show_progress(self) -> None:
        state = self._state
        current = state.current if state is not None else None
        if state is None or current is None:
            return
        live = current.is_live or not current.duration
        self.total.setText(t("Live") if current.is_live else track_length(current) or "?:??")
        self.seek.setEnabled(self._hosting_here and state.can_seek and not live)
        self.seek.setMaximum(max(1, current.duration))
        position = self.position()
        self.seek.show_value(0 if live else int(position))
        if not self.seek.dragging:
            self.elapsed.setText(clock(position))

    def _set_cover(self, url: str) -> None:
        if url == self._cover_url:
            return
        self._cover_url = url
        self.cover.setPixmap(QPixmap())
        self.cover.setText("♪")
        if url:
            self.covers.get(url)

    def _cover_loaded(self, url: str, data: bytes) -> None:
        if url != self._cover_url or not data:
            return
        picture = QPixmap()
        if not picture.loadFromData(data):
            return
        size = QSize(COVER_SIZE, COVER_SIZE)
        picture = picture.scaled(
            size,
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation,
        )
        # Crop to a square from the middle (video thumbnails are wide).
        x = (picture.width() - COVER_SIZE) // 2
        y = (picture.height() - COVER_SIZE) // 2
        self.cover.setText("")
        self.cover.setPixmap(picture.copy(x, y, COVER_SIZE, COVER_SIZE))

    def has_cover(self) -> bool:
        return not self.cover.pixmap().isNull()

    def _show_queue(self, state: RemoteState | None) -> None:
        tracks = list(state.queue) if state is not None else []
        moving = self._busy(("move", "remove")) or (
            state is not None and state.updated < self._queue_changed_at
        )
        if not moving and [track.id for track in tracks] != [track.id for track in self._queue]:
            self._queue = tracks
            self._draw_queue()
        elif not moving and tracks != self._queue:
            self._queue = tracks  # same order, new details (a title found later)
            self._draw_queue()
        queued = state.queued if state is not None else 0
        self.queue_count.setText(str(queued) if queued else "")
        hidden = queued - len(self._queue)
        self.queue_more.setText(t("And {count} more.", count=hidden) if hidden > 0 else "")
        self.queue_more.setVisible(hidden > 0)
        self.queue_list.setEnabled(state is not None)

    def _draw_queue(self) -> None:
        self.queue_list.clear()
        for number, track in enumerate(self._queue, start=1):
            row = QueueRow(number, track)
            row.remove.clicked.connect(lambda _=False, track=track: self._remove_from_queue(track))
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, track.id)
            item.setFlags(
                Qt.ItemFlag.ItemIsEnabled
                | Qt.ItemFlag.ItemIsSelectable
                | Qt.ItemFlag.ItemIsDragEnabled
            )
            item.setSizeHint(row.sizeHint())
            self.queue_list.addItem(item)
            self.queue_list.setItemWidget(item, row)
        empty = not self._queue
        self.queue_empty.setVisible(empty)
        self.queue_list.setVisible(not empty)
        if not empty:
            row_height = self.queue_list.sizeHintForRow(0)
            rows = min(len(self._queue), QUEUE_VISIBLE_ROWS)
            frame = 2 * self.queue_list.frameWidth() + 8  # the padding in the style sheet
            self.queue_list.setFixedHeight(rows * row_height + frame)

    def queue_rows(self) -> list[QueueRow]:
        rows: list[QueueRow] = []
        for index in range(self.queue_list.count()):
            widget = self.queue_list.itemWidget(self.queue_list.item(index))
            if isinstance(widget, QueueRow):
                rows.append(widget)
        return rows

    def _set_results(self, results: tuple[TrackInfo, ...]) -> None:
        self._results = results
        while self.results_rows.count():
            item = self.results_rows.takeAt(0)
            if item is not None and (widget := item.widget()) is not None:
                widget.deleteLater()
        for track in results:
            self.results_rows.addWidget(self._result_row(track))
        self.results_box.setVisible(bool(results))

    def _result_row(self, track: TrackInfo) -> QWidget:
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        names = QVBoxLayout()
        names.setSpacing(0)
        names.addWidget(ElidedLabel(track.title))
        details = " · ".join(part for part in (track.uploader, track_length(track)) if part)
        if details:
            names.addWidget(ElidedLabel(details, role="muted"))
        layout.addLayout(names, stretch=1)
        play = button(t("Play"))
        play.setToolTip(t("Play now"))
        play.clicked.connect(lambda: self._play_result("play_now", track))
        layout.addWidget(play)
        add = button(t("Add"))
        add.setToolTip(t("Add to queue"))
        add.clicked.connect(lambda: self._play_result("enqueue", track))
        layout.addWidget(add)
        row.setProperty("track_url", track.url)
        return row

    def result_rows(self) -> list[QWidget]:
        rows: list[QWidget] = []
        for index in range(self.results_rows.count()):
            item = self.results_rows.itemAt(index)
            if item is not None and (widget := item.widget()) is not None:
                rows.append(widget)
        return rows

    def _fill_channels(self, state: RemoteState) -> None:
        chosen = self.channel.currentData()
        several_servers = len({channel.guild for channel in state.channels}) > 1
        items: list[tuple[str, int | None]] = []
        for channel in state.channels:
            text = f"{channel.guild} · {channel.name}" if several_servers else channel.name
            if channel.listeners:
                text += " " + t("({listeners} here)", listeners=channel.listeners)
            items.append((text, channel.id))
        if not items:
            items.append((t("No voice channels the bot can join"), None))
        count = self.channel.count()
        current = [(self.channel.itemText(i), self.channel.itemData(i)) for i in range(count)]
        if current == items:
            return
        self.channel.blockSignals(True)
        self.channel.clear()
        for text, channel_id in items:
            self.channel.addItem(text, channel_id)
        index = self.channel.findData(chosen) if isinstance(chosen, int) else -1
        self.channel.setCurrentIndex(max(index, 0))
        self.channel.blockSignals(False)
