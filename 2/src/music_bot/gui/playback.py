"""The playback card: what plays, the queue, and a field for a link or a song name.

It talks to the bot running on this computer through the files in remote.py, so it works only
while this computer hosts the bot. Elsewhere it stays visible but disabled, with a hint.
"""

import html
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QEvent, QMimeData, QPointF, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QDragEnterEvent,
    QDragMoveEvent,
    QDropEvent,
    QEnterEvent,
    QIcon,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPalette,
    QPixmap,
    QPolygonF,
    QResizeEvent,
    QWheelEvent,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QBoxLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QSizePolicy,
    QSlider,
    QStyle,
    QStyleOptionSlider,
    QVBoxLayout,
    QWidget,
)

from ..core.i18n import t
from ..host.remote import Action, Mailbox, RemoteReply, RemoteRequest, RemoteState, TrackInfo
from . import decor as drawn
from . import icons, looks, theme
from .covers import CoverLoader, is_web_address
from .experimental import switch as experiment
from .widgets import UNLIMITED, Card, Picker, ResultLabel, button, label, restyle

# How often the card looks at what the bot reports, and how long it waits for an answer.
POLL_MS = 500
# Finding a playlist can take a while.
REPLY_TIMEOUT_SECONDS = 90.0
# The whole queue comes at once; a bot from before 0.2.10 never answers this request.
QUEUE_REPLY_TIMEOUT_SECONDS = 10.0
OTHER_HOST_HINT = (
    "This works on the computer that plays the music. From here, use /play in Discord."
)
COVER_SIZE = 72
# The friends' window shows the player large: a big cover, and small ones in the queue.
PLAYER_COVER_SIZE = 220
# The deck's cover is smaller, leaving room for the display and the VU meters.
DECK_COVER_SIZE = 184
QUEUE_COVER_SIZE = 40
PLAYER_TRACK_WIDTH = 640
# The same beside the cover in a wide window: up to about a 1920-pixel-wide window.
PLAYER_WIDE_TRACK_WIDTH = 900
# The wide player look needs at least this much width; narrower, it is one column.
PLAYER_WIDE_MIN = 760
# The deck (an amber display and VU meters beside the cover) needs more.
DECK_WIDE_MIN = 900
# The queue list grows with the queue up to this many rows, then scrolls.
QUEUE_VISIBLE_ROWS = 8
# In the player look's two columns the queue fills its column; it shows at least this many rows.
QUEUE_LEAST_ROWS = 3
# The wide player's cover grows with the window: this share of the width, within these sizes.
WIDE_COVER_SHARE = 0.2
WIDE_COVER_LIMITS = (PLAYER_COVER_SIZE, 300)
# While the volume slider is dragged, the bot hears the new level this often, so that the
# sound follows the hand. The slider keeps showing what was picked until the bot reports it,
# or for this long at most (another change, such as /volume in Discord, wins after that).
VOLUME_SEND_MS = 120
VOLUME_HOLD_SECONDS = 3.0
# After the bot took a seek, the slider stays at the new point until a report shows the track
# there (within SEEK_NEAR_SECONDS), or for SEEK_HOLD_SECONDS at most: a report written before
# the seek would otherwise pull the slider back for a moment.
SEEK_NEAR_SECONDS = 2.0
SEEK_HOLD_SECONDS = 4.0
# A track the bot skipped (it could not be played) is shown with the reason, if this recent.
PROBLEM_SHOW_SECONDS = 600.0
# The experimental chewing-gum bar (experimental/switch.py): the handle goes only this share of
# the way to where the mouse pulls it, and stays there when let go (the gum springs back).
GUM_KEEP = 0.6

_PLAY_ACTIONS = ("play_now", "enqueue", "search")
_CONTROL_ACTIONS = ("toggle_pause", "next", "previous", "shuffle", "loop", "clear")
# The repeat button goes round these, as /loop in Discord sets them.
_LOOP_NEXT = {"off": "track", "track": "queue", "queue": "off"}
_LOOP_TIPS = {
    "off": "Repeat: off. Click to repeat the track",
    "track": "Repeat: the track. Click to repeat the queue",
    "queue": "Repeat: the queue. Click to turn it off",
}


def link_in(mime: QMimeData) -> str | None:
    """A web link dragged onto the window (from a browser's address bar or a page)."""
    for url in mime.urls():
        text = url.toString()
        if is_web_address(text):
            return text
    if mime.hasText():
        lines = mime.text().strip().splitlines()
        if lines and is_web_address(lines[0].strip()):
            return lines[0].strip()
    return None


def added_by(track: TrackInfo) -> str:
    """'added by Петя', or empty when nobody is named (an older bot, a nameless window)."""
    return t("added by {name}", name=track.added_by) if track.added_by else ""


def joined(*parts: str) -> str:
    return " · ".join(part for part in parts if part)


def clock(seconds: float) -> str:
    """3:07, or 1:02:03 for an hour or more."""
    hours, rest = divmod(max(0, int(seconds)), 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02}:{secs:02}" if hours else f"{minutes}:{secs:02}"


def track_length(track: TrackInfo) -> str:
    if track.is_live:
        return t("Live")
    return clock(track.duration) if track.duration else ""


def square(picture: QPixmap, size: int) -> QPixmap:
    """The picture filled into a size x size square, cut from the middle (thumbnails are wide)."""
    picture = picture.scaled(
        QSize(size, size),
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation,
    )
    x = (picture.width() - size) // 2
    y = (picture.height() - size) // 2
    return picture.copy(x, y, size, size)


def transport_icon(shape: str, color: QColor, size: int, disabled: QColor | None = None) -> QIcon:
    """A drawn play, pause, previous or next sign: the same on every computer, unlike the
    ⏮ ⏸ ⏭ characters, which some fonts draw tiny. `disabled` is its color when greyed out."""
    icon = QIcon(_sign(shape, color, size))
    if disabled is not None:
        icon.addPixmap(_sign(shape, disabled, size), QIcon.Mode.Disabled)
    return icon


def _sign(shape: str, color: QColor, size: int) -> QPixmap:
    scale = 2  # sharp on high-DPI screens too
    side = size * scale
    pixmap = QPixmap(side, side)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(color)

    def triangle(left: float, right: float, *, pointing_right: bool) -> None:
        tip, base = (right, left) if pointing_right else (left, right)
        painter.drawPolygon(
            QPolygonF(
                [
                    QPointF(side * base, side * 0.18),
                    QPointF(side * tip, side * 0.5),
                    QPointF(side * base, side * 0.82),
                ]
            )
        )

    def bar(left: float, width: float) -> None:
        radius = side * width * 0.3
        painter.drawRoundedRect(
            QRectF(side * left, side * 0.18, side * width, side * 0.64), radius, radius
        )

    if shape == "play":
        triangle(0.26, 0.84, pointing_right=True)
    elif shape == "pause":
        bar(0.24, 0.18)
        bar(0.58, 0.18)
    elif shape == "next":
        triangle(0.16, 0.7, pointing_right=True)
        bar(0.7, 0.12)
    else:  # previous
        bar(0.18, 0.12)
        triangle(0.3, 0.84, pointing_right=False)
    painter.end()
    pixmap.setDevicePixelRatio(scale)
    return pixmap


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
    gum_moved = Signal()  # the gum (experimental) was pulled
    gum_released = Signal(float)  # let go, with where the mouse pulled it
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

    def __init__(self, painted: str = "") -> None:
        super().__init__(Qt.Orientation.Horizontal)
        self._dragging = False
        # "segments" or "bars": drawn by decor.paint_segments instead of the style sheet.
        self.painted = painted
        # The experimental chewing gum: the value lags behind the mouse (GUM_KEEP).
        self.gum = False
        self.gum_pull: float | None = None  # where the mouse pulls the gum, while it does
        self._gum_anchor = 0
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        if painted:
            self.setMinimumHeight(22 if painted == "segments" else 30)

    @property
    def dragging(self) -> bool:
        return self._dragging

    def show_value(self, value: int) -> None:
        """Set the value from outside, unless the user is moving the slider."""
        if not self._dragging:
            self.blockSignals(True)
            self.setValue(value)
            self.blockSignals(False)

    def x_of(self, value: int) -> float:
        """Where the handle's middle is for a value (the opposite of value_at)."""
        span_values = max(1, self.maximum() - self.minimum())
        share = (value - self.minimum()) / span_values
        if self.painted:
            inset = getattr(self, "inset", 0)
            return inset + share * max(1, self.width() - 2 * inset)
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
        return groove.x() + handle.width() / 2 + share * span

    def _gum_value(self, x: float) -> int:
        target = self.value_at(x)
        return round(self._gum_anchor + (target - self._gum_anchor) * GUM_KEEP)

    def value_at(self, x: float) -> int:
        if self.painted:
            inset = getattr(self, "inset", 0)
            share = max(0.0, min((x - inset) / max(1, self.width() - 2 * inset), 1.0))
            return self.minimum() + round(share * (self.maximum() - self.minimum()))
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
        x = event.position().x()
        if self.gum:
            self._gum_anchor = self.value()
            self.gum_pull = x
            self.setValue(self._gum_value(x))
            self.gum_moved.emit()
        else:
            self.setValue(self.value_at(x))
        event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if not self._dragging:
            super().mouseMoveEvent(event)
            return
        x = event.position().x()
        if self.gum_pull is not None:
            self.gum_pull = x
            self.setValue(self._gum_value(x))
            self.gum_moved.emit()
        else:
            self.setValue(self.value_at(x))
        event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if not self._dragging:
            super().mouseReleaseEvent(event)
            return
        self._dragging = False
        x = event.position().x()
        if self.gum_pull is not None:
            self.gum_pull = None
            self.setValue(self._gum_value(x))
            self.gum_released.emit(x)
        else:
            self.setValue(self.value_at(x))
        event.accept()
        self.picked.emit(self.value())

    def wheelEvent(self, event: QWheelEvent) -> None:
        event.ignore()

    def keyReleaseEvent(self, event: QKeyEvent) -> None:
        super().keyReleaseEvent(event)
        if event.key() in self._KEYS and not event.isAutoRepeat():
            self.picked.emit(self.value())

    def paintEvent(self, event: QPaintEvent) -> None:
        if not self.painted:
            super().paintEvent(event)
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        drawn.paint_segments(self, painter, bars=self.painted == "bars")
        painter.end()


class QueueRow(QWidget):
    """One track waiting in the queue: its number, title and length, and a remove button.

    In the player look it also has a small cover and the uploader under the title; the grip
    and the remove button show while the mouse is over the row.
    """

    def __init__(self, number: int, track: TrackInfo, *, cover: bool = False) -> None:
        super().__init__()
        self.track = track
        self.player = cover
        lcd = cover and theme.decor("lcd")
        zero = lcd or (cover and theme.decor("zero"))
        row = QHBoxLayout(self)
        row.setContentsMargins(6, 3, 2, 3)
        row.setSpacing(10 if cover else 8)
        self.grip = label("≡", role="muted", wrap=False)
        self.grip.setToolTip(t("Drag to reorder"))
        self.number = label(
            f"{number:02d}" if zero else (str(number) if cover else f"{number}."),
            role="queueNumber" if cover else "muted",
            wrap=False,
        )
        self.cover: QLabel | None = None
        if cover:
            # The number and the grip share one place: the grip shows while the mouse is over.
            spot = QWidget()
            spot_box = QHBoxLayout(spot)
            spot_box.setContentsMargins(0, 0, 0, 0)
            spot_box.addWidget(self.number, alignment=Qt.AlignmentFlag.AlignCenter)
            spot_box.addWidget(self.grip, alignment=Qt.AlignmentFlag.AlignCenter)
            spot.setFixedWidth(self.number.fontMetrics().horizontalAdvance("000") + 6)
            self.grip.hide()
            row.addWidget(spot)
            self.cover = QLabel("♪")
            self.cover.setObjectName("smallCover")
            self.cover.setFixedSize(QUEUE_COVER_SIZE, QUEUE_COVER_SIZE)
            self.cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
            row.addWidget(self.cover)
        else:
            row.addWidget(self.grip)
            row.addWidget(self.number)
        names = QVBoxLayout()
        names.setSpacing(0)
        title = track.title.upper() if lcd else track.title
        self.title = ElidedLabel(title, role="queueTitle" if cover else None)
        names.addWidget(self.title)
        # Under the title: the uploader (in the player look) and who added the track.
        under = joined(track.uploader if cover else "", added_by(track))
        self.under: ElidedLabel | None = None
        if under:
            self.under = ElidedLabel(under.upper() if lcd else under, role="muted")
            names.addWidget(self.under)
        row.addLayout(names, stretch=1)
        self.length = label(track_length(track), role="queueTime" if cover else "muted", wrap=False)
        row.addWidget(self.length)
        self.remove = button("×", kind="icon")
        self.remove.setToolTip(t("Remove from the queue"))
        row.addWidget(self.remove)
        if cover:
            keep = self.remove.sizePolicy()
            keep.setRetainSizeWhenHidden(True)
            self.remove.setSizePolicy(keep)
            self.remove.hide()
            if looks.current() is not None:
                from .looks import tune as look_tune

                look_tune.queue_row(self)

    def enterEvent(self, event: QEnterEvent) -> None:
        super().enterEvent(event)
        if self.player:
            self.number.hide()
            self.grip.show()
            self.remove.show()

    def leaveEvent(self, event: QEvent) -> None:
        super().leaveEvent(event)
        if self.player:
            self.grip.hide()
            self.number.show()
            self.remove.hide()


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

    link_dropped = Signal(str)  # a link from outside the window, to add to the queue

    def ids(self) -> list[str]:
        return [str(self.item(row).data(Qt.ItemDataRole.UserRole)) for row in range(self.count())]

    def _outside_link(self, event: QDragEnterEvent | QDragMoveEvent | QDropEvent) -> str | None:
        return link_in(event.mimeData()) if event.source() is not self else None

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if self._outside_link(event) is not None:
            event.acceptProposedAction()
            return
        super().dragEnterEvent(event)

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        if self._outside_link(event) is not None:
            event.acceptProposedAction()
            return
        super().dragMoveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        if (link := self._outside_link(event)) is not None:
            event.acceptProposedAction()
            self.link_dropped.emit(link)
            return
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
    # For "queue": called with every track, or None when the bot could not send them.
    done: Callable[[list[TrackInfo] | None], None] | None = None


class PlaybackPanel(Card):
    changed = Signal()  # what it shows changed: the tray menu follows it
    save_requested = Signal()  # "Save as playlist" over the queue (in the player look)

    def __init__(
        self,
        runtime_dir: Path,
        covers: CoverLoader | None = None,
        *,
        player: bool = False,
        wide: bool = False,
    ) -> None:
        # `player`: the look of a music app, with a big cover and the queue and the search field
        # in cards of their own. `wide`: with room enough, the cover beside the track and the
        # cards in two columns (the main window); otherwise one centered column.
        super().__init__(None if player else t("Playback"))
        self.player = player
        self.wide = player and wide
        self._cover_size = PLAYER_COVER_SIZE if player else COVER_SIZE
        self._queue_covers: dict[str, list[QLabel]] = {}
        # the window's library card, which a skin's look places beside the queue
        self.library_card: QWidget | None = None
        self.mailbox = Mailbox(runtime_dir)
        # Asks before clearing the queue; an attribute so that tests can answer it.
        self.confirm: Callable[[str], bool] = lambda question: (
            QMessageBox.question(self, t("Clear the queue"), question)
            == QMessageBox.StandardButton.Yes
        )
        self.setAcceptDrops(True)  # a link dragged from a browser goes into the queue
        self.covers = covers or CoverLoader()
        self.covers.loaded.connect(self._cover_loaded)
        self._hosting_here = False
        self._hint = ""
        self._elsewhere = False  # the music plays on another computer
        self._state: RemoteState | None = None
        self._pending: dict[str, _Pending] = {}
        self._cover_url = ""
        self._seek_target: float | None = None
        self._seek_track = ""  # the track the seek was for
        self._seek_answered_at: float | None = None  # when the bot took it (monotonic)
        self._problem_seen = 0.0  # the bot's problem_at of the last skipped track shown
        # The volume the user picked, shown until the bot reports it (see VOLUME_HOLD_SECONDS).
        self._volume_target: int | None = None
        self._volume_target_at = 0.0
        self._volume_sent: int | None = None
        self._volume_timer = QTimer(self)
        self._volume_timer.setSingleShot(True)
        self._volume_timer.setInterval(VOLUME_SEND_MS)
        self._volume_timer.timeout.connect(self._send_volume)
        self._queue: list[TrackInfo] = []  # what the queue list shows, in its order
        # After the bot changed the queue for us, its report from before that is out of date.
        self._queue_changed_at = 0.0
        self._results: tuple[TrackInfo, ...] = ()
        self._lcd = False  # the skin shows the track on an amber display (set by _build_player)
        self._has_track = False  # a track is shown (not the line about nothing playing)

        self.now_line = label(role="muted")
        self.result = ResultLabel()
        if player:
            self._build_player()
        else:
            self.body.addWidget(self.now_line)
            self._build_track_card()
            self._build_controls()
            self._build_search(self.body)
            self.body.addWidget(self.result)
            self._build_queue(self.body)
        self._draw_queue()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self.poll)
        self._timer.start(POLL_MS)
        # The experimental odd volume controls reach a louder level slowly (experimental/switch.py).
        self._ramp_target: int | None = None
        # A level picked there while the bot can't be reached; sent once it can.
        self._offline_volume: int | None = None
        self._ramp = QTimer(self)
        self._ramp.setInterval(experiment.RAMP_MS)
        self._ramp.timeout.connect(self._ramp_on)
        self._show()
        self.experiment = experiment.attach(self)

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

    def _make_controls(self) -> None:
        self.previous = button("⏮")
        self.previous.setToolTip(t("Previous"))
        self.previous.clicked.connect(lambda: self._send("previous"))
        self.pause = button("⏯")
        self.pause.setToolTip(t("Pause"))
        self.pause.clicked.connect(lambda: self._send("toggle_pause"))
        self.next = button("⏭")
        self.next.setToolTip(t("Next"))
        self.next.clicked.connect(lambda: self._send("next"))
        self.speaker = label("🔊", wrap=False)
        self.speaker.setToolTip(t("Volume"))
        self.volume: PickSlider | drawn.Knob
        if self.player and theme.decor("knob"):
            self.volume = drawn.Knob()
        else:
            self.volume = PickSlider("bars" if self.player and theme.decor("bars") else "")
            self.volume.setMinimumWidth(90)
        self.volume.setRange(0, 100)
        self.volume.setValue(100)
        self.volume.setToolTip(t("Volume"))
        self.volume.valueChanged.connect(self._volume_moved)
        self.volume.picked.connect(self._volume_picked)
        self.volume_label = label("100%", role="muted", wrap=False)
        self.volume_label.setMinimumWidth(self.volume_label.fontMetrics().horizontalAdvance("100%"))
        # The experimental version's starred way, drawn in place of the slider (see
        # experimental/switch.py); empty and hidden otherwise.
        self.way_card = QWidget()
        self.way_card.setObjectName("wayCard")
        way = QVBoxLayout(self.way_card)
        way.setContentsMargins(0, 0, 0, 0)
        self.way_card.hide()

    def _build_controls(self) -> None:
        self._make_controls()
        controls = QHBoxLayout()
        controls.setSpacing(8)
        for widget in (self.previous, self.pause, self.next):
            widget.setMinimumHeight(36)
            controls.addWidget(widget)
        controls.addSpacing(10)
        controls.addWidget(self.speaker)
        controls.addWidget(self.volume, stretch=1)
        controls.addWidget(self.volume_label)
        self.body.addLayout(controls)
        # the row is too narrow for the starred way: it comes right under it
        self.body.addWidget(self.way_card, alignment=Qt.AlignmentFlag.AlignHCenter)

    def _build_player(self) -> None:
        """The player look: a big cover, the track, round controls, the queue and Add music.

        It has two arrangements (see `_arrange`): a column with everything centered, and, with
        `wide` and room enough, the cover beside the track and the cards in two columns. A skin
        can ask for more (skins.DECOR): an amber display, VU meters, a knob, square keys.
        """
        self.setObjectName("player")
        self.body.setContentsMargins(0, 0, 0, 0)
        self.body.setSpacing(16)
        self._lcd = theme.decor("lcd")
        if self._lcd:
            self._cover_size = DECK_COVER_SIZE

        self.cover = QLabel("♪")
        self.cover.setObjectName("bigCover")
        self.cover.setFixedSize(self._cover_size, self._cover_size)
        self.cover.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Above the title in the wide look: "Now playing" and the voice channel.
        self.eyebrow = QWidget()
        eyebrow = QHBoxLayout(self.eyebrow)
        eyebrow.setContentsMargins(0, 0, 0, 0)
        eyebrow.setSpacing(12)
        mark = "▶ " if theme.decor("mark") else ""
        self.playing_label = label(mark + t("Now playing").upper(), role="eyebrow", wrap=False)
        eyebrow.addWidget(self.playing_label)
        self.channel_chip = label("", role="chip", wrap=False)
        self.channel_chip.hide()  # shown by _show_track when the skin names the channel there
        eyebrow.addWidget(self.channel_chip)
        eyebrow.addStretch(1)

        # With nothing playing, a big line takes the title's place (the hint goes under it).
        self.idle_title = label(t("Nothing is playing"), role="playerTitle", wrap=False)
        self.idle_title.hide()

        self.track_card = QWidget()
        layout = QVBoxLayout(self.track_card)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self.title = ElidedLabel(role="playerTitle")
        self.uploader = ElidedLabel(role="lcdLine" if self._lcd else "muted")
        # The display: on its own amber screen in the deck, plain text otherwise.
        self.lcd_line = label("", role="lcdLine", wrap=False)
        self.lcd = QFrame()
        self.lcd.setObjectName("lcd" if self._lcd else "trackText")
        text = QVBoxLayout(self.lcd)
        text.setSpacing(4)
        if self._lcd:
            text.setContentsMargins(20, 12, 20, 14)
            text.addWidget(self.lcd_line)
            for glowing in (self.lcd_line, self.title, self.uploader):
                drawn.glow(glowing, theme.ACCENT)
        else:
            text.setContentsMargins(0, 0, 0, 0)
            text.addWidget(self.lcd_line)
            self.lcd_line.hide()
        text.addWidget(self.title)
        text.addWidget(self.uploader)
        top = QHBoxLayout()
        top.setSpacing(16)
        top.addWidget(self.lcd, stretch=1)
        # Two VU meters beside the display; they follow the rhythm, not the sound (see decor).
        self.meters = QWidget()
        meters = QVBoxLayout(self.meters)
        meters.setContentsMargins(0, 0, 0, 0)
        meters.setSpacing(6)
        pair = QHBoxLayout()
        pair.setSpacing(10)
        self.vu = (drawn.VuMeter("L", 1), drawn.VuMeter("R", 2))
        for meter in self.vu:
            pair.addWidget(meter)
        meters.addLayout(pair)
        meters.addWidget(
            label("STEREO", role="deckCaption", wrap=False), alignment=Qt.AlignmentFlag.AlignHCenter
        )
        meters.addStretch(1)
        top.addWidget(self.meters)
        self.meters.setVisible(theme.decor("vu"))
        layout.addLayout(top)
        layout.addSpacing(14 if self._lcd else 10)
        self.seek = PickSlider("segments" if theme.decor("segments") else "")
        self.seek.setObjectName("seek")
        self.seek.setToolTip(t("Click or drag to jump in the track"))
        self.seek.valueChanged.connect(self._seek_dragged)
        self.seek.picked.connect(self._seek_picked)
        layout.addWidget(self.seek)
        times = QHBoxLayout()
        self.elapsed = label("0:00", role="time", wrap=False)
        times.addWidget(self.elapsed)
        times.addStretch(1)
        self.total = label("0:00", role="time", wrap=False)
        times.addWidget(self.total)
        layout.addLayout(times)
        if self._lcd:
            for glowing in (self.elapsed, self.total):
                drawn.glow(glowing, theme.ACCENT, 10)

        self._make_controls()
        keys = theme.decor("keys")
        if keys:
            # Square metal keys, as on a tape deck.
            for widget in (self.previous, self.pause, self.next):
                widget.setProperty("kind", "key")
                widget.setFixedSize(76, 52)
            self._icon_sizes = {"previous": 18, "pause": 20, "next": 18}
        else:
            for widget in (self.previous, self.next):
                widget.setProperty("kind", "transport")
                widget.setFixedSize(48, 48)
            self.pause.setProperty("kind", "play")
            self.pause.setFixedSize(68, 68)
            self._icon_sizes = {"previous": 22, "pause": 26, "next": 22}
        for name, widget in (
            ("previous", self.previous),
            ("pause", self.pause),
            ("next", self.next),
        ):
            widget.setText("")
            widget.setIconSize(QSize(self._icon_sizes[name], self._icon_sizes[name]))
        self._icons: dict[str, tuple[str, str]] = {}  # what each button shows now
        self.transport = QWidget()
        transport = QHBoxLayout(self.transport)
        transport.setContentsMargins(0, 0, 0, 0)
        transport.setSpacing(10 if keys else 28)
        for widget in (self.previous, self.pause, self.next):
            transport.addWidget(widget)
        self.volume_box = QWidget()
        volume = QHBoxLayout(self.volume_box)
        volume.setContentsMargins(0, 0, 0, 0)
        volume.setSpacing(10)
        if isinstance(self.volume, drawn.Knob):
            # VOLUME, the level on a small display, and the knob.
            self.speaker.hide()
            volume.addWidget(label("VOLUME", role="deckCaption", wrap=False))
            self.volume_label.setProperty("role", "lcdValue")
            self.volume_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.volume_label.setFixedSize(54, 38)
            drawn.glow(self.volume_label, theme.ACCENT, 10)
            volume.addWidget(self.volume_label)
            volume.addWidget(self.volume)
            volume.addWidget(self.way_card)
        else:
            volume.addWidget(self.speaker)
            self.volume.setFixedWidth(180)
            volume.addWidget(self.volume)
            volume.addWidget(self.way_card)
            volume.addWidget(self.volume_label)
        # The transport, and in the wide look the volume on the right of it.
        self.controls = QWidget()
        self.controls_box = QHBoxLayout(self.controls)
        self.controls_box.setContentsMargins(0, 0, 0, 0)

        self.info = QWidget()
        self.info.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.info_box = QVBoxLayout(self.info)
        self.info_box.setContentsMargins(0, 0, 0, 0)
        self.info_box.setSpacing(10)

        # The cover and the track, in a panel of its own when the skin draws one (the deck).
        self.hero_frame = drawn.Plate()
        self.hero_frame.setObjectName("hero")
        self.hero_frame.art_behind = self.cover
        self.hero = QBoxLayout(QBoxLayout.Direction.TopToBottom, self.hero_frame)
        margin = 24 if theme.decor("screws") or theme.decor("sunset") else 0
        self.hero.setContentsMargins(margin, margin, margin, margin)
        self.hero.addWidget(self.cover)
        self.hero.addWidget(self.info)
        self.body.addWidget(self.hero_frame)

        self.queue_card = Card()
        self._build_queue(self.queue_card.body)
        self.queue_list.setObjectName("playerQueue")
        self.add_card = Card(self._caption(t("Add music")))
        self._build_search(self.add_card.body)
        self.add_card.body.addWidget(self.result)
        # The queue on the left and Add music (and what the window adds) on the right.
        # Both columns reach down to the bottom of the window: the queue takes the height on
        # the left, and the card added beside (the library) on the right.
        self.left_column = QVBoxLayout()
        self.left_column.setSpacing(16)
        self.left_column.addWidget(self.queue_card, stretch=1)
        self.right_column = QVBoxLayout()
        self.right_column.setSpacing(16)
        self.right_column.addWidget(self.add_card)
        self.right_column.addStretch(1)
        self.columns = QBoxLayout(QBoxLayout.Direction.TopToBottom)
        self.columns.setSpacing(16)
        self.columns.addLayout(self.left_column, stretch=3)
        self.columns.addLayout(self.right_column, stretch=2)
        self.body.addLayout(self.columns, stretch=1)

        self.wide_now = False
        self._arrange(wide=False)

    def _caption(self, text: str) -> str:
        """A card title as the skin writes it (in capitals on the deck)."""
        return text.upper() if self.player and theme.decor("upper") else text

    def add_beside(self, widget: QWidget) -> None:
        """Put a card under Add music (in the player look; below the queue when narrow).

        The card takes the rest of the column's height.
        """
        end = self.right_column.count() - 1  # the stretch at the bottom
        self.right_column.insertWidget(end, widget, stretch=1)
        self.right_column.setStretch(self.right_column.count() - 1, 0)

    def _arrange(self, *, wide: bool) -> None:
        """Lay the player out wide (cover beside the track, two columns) or as one column."""
        self.wide_now = wide
        if getattr(self, "_lk_tuned", False):
            # The look places everything itself (see looks.tune).
            from .looks import tune as look_tune

            look_tune.arranged(self)
            return
        for box in (self.info_box, self.controls_box):
            while box.count():
                box.takeAt(0)
        center = Qt.AlignmentFlag.AlignHCenter
        while self.hero.count() > 2:  # the stretch after the track (wide only)
            self.hero.takeAt(2)
        if wide:
            self.hero.setDirection(QBoxLayout.Direction.LeftToRight)
            self.hero.setSpacing(32)
            self.hero.setAlignment(self.cover, Qt.AlignmentFlag.AlignTop)
            self.hero.setAlignment(self.info, Qt.AlignmentFlag.AlignVCenter)
            # A maximized window on a large screen: the bar and the volume stop at a
            # comfortable length instead of running on under the skin's picture.
            self.info.setMaximumWidth(PLAYER_WIDE_TRACK_WIDTH)
            # The track takes the width up to its maximum, then the rest is left empty (the
            # cover and the track stay on the left).
            self.hero.setStretch(1, 100)
            self.hero.addStretch(1)
            self.info_box.addWidget(self.eyebrow)
            self.info_box.addWidget(self.idle_title)
            self.info_box.addWidget(self.now_line)
            self.info_box.addWidget(self.track_card)
            self.info_box.addWidget(self.controls)
            self.controls_box.addWidget(self.transport)
            self.controls_box.addStretch(1)
            self.controls_box.addWidget(self.volume_box)
            text_align = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
            self.columns.setDirection(QBoxLayout.Direction.LeftToRight)
        else:
            self.hero.setDirection(QBoxLayout.Direction.TopToBottom)
            self.hero.setSpacing(12)
            self.hero.setAlignment(self.cover, center)
            # No alignment: the track takes the width up to its maximum and stays centered
            # (aligned, it would shrink to its smallest size and the bar with it).
            self.hero.setAlignment(self.info, Qt.AlignmentFlag(0))
            # In a wide window the bar stays a comfortable length under the cover.
            self.info.setMaximumWidth(PLAYER_TRACK_WIDTH)
            self.info_box.addWidget(self.idle_title)
            self.info_box.addWidget(self.now_line)
            self.info_box.addWidget(self.track_card)
            self.info_box.addWidget(self.controls)
            self.info_box.addWidget(self.volume_box, alignment=center)
            self.controls_box.addStretch(1)
            self.controls_box.addWidget(self.transport)
            self.controls_box.addStretch(1)
            text_align = Qt.AlignmentFlag.AlignCenter
            self.columns.setDirection(QBoxLayout.Direction.TopToBottom)
        # "Now playing" only over a track; with nothing playing the big line says so.
        self.eyebrow.setVisible(wide and not self._lcd and self._has_track)
        self.meters.setVisible(wide and theme.decor("vu"))
        for text in (self.title, self.uploader, self.now_line, self.lcd_line, self.idle_title):
            text.setAlignment(text_align)
        for title in (self.title, self.idle_title):
            title.setProperty("hero", "true" if wide else "")
            restyle(title)
        if self.player:
            # In one column the heart alone, so that the queue's header fits a narrow window.
            save = self._caption(t("Save as playlist"))
            self.save_link.setText(save if wide else "")
            self.save_link.setToolTip("" if wide else save)
        self._fit_cover()
        self._fit_queue()
        if self._state is not None:
            self._show()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        if self.player:
            least = DECK_WIDE_MIN if self._lcd or theme.decor("vu") else PLAYER_WIDE_MIN
            wide = self.wide and event.size().width() >= least
            if wide != self.wide_now:
                self._arrange(wide=wide)
            else:
                self._fit_cover()

    def _fit_cover(self) -> None:
        """The cover's size: it grows with a wide window, so that the top is not a thin strip."""
        if getattr(self, "_lk_tuned", False):
            return
        if self._lcd:
            size = DECK_COVER_SIZE
        elif self.wide_now:
            least, most = WIDE_COVER_LIMITS
            size = max(least, min(most, round(self.width() * WIDE_COVER_SHARE)))
        else:
            size = PLAYER_COVER_SIZE
        if size == self._cover_size:
            return
        self._cover_size = size
        self.cover.setFixedSize(size, size)
        data = self.covers.cached(self._cover_url) if self._cover_url else None
        if data:
            self._cover_loaded(self._cover_url, data)

    def _build_search(self, into: QVBoxLayout) -> None:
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
        into.addLayout(field_row)

        self.channel_label = label(t("Voice channel:"), wrap=False)
        self.channel = Picker()
        self.play_now = button(t("Play now"), kind="primary")
        self.play_now.clicked.connect(lambda: self._send("play_now"))
        self.enqueue = button(t("Add to queue"))
        self.enqueue.clicked.connect(lambda: self._send("enqueue"))
        if self.player:
            # As in a music app: a magnifier in the field (it shows matches to choose from),
            # and under it the channel, Add to queue and Play in one row.
            self.query.setObjectName("searchField")
            self.query.setPlaceholderText(t("Link or song name"))
            self.search.hide()
            self.search_action = self.query.addAction(
                icons.icon("search", theme.MUTED, 16), QLineEdit.ActionPosition.LeadingPosition
            )
            self.search_action.setToolTip(t("Show a few matches to choose from"))
            self.search_action.triggered.connect(lambda: self._send("search"))
            self.query.setMinimumHeight(44)
            self.play_now.setText(self._caption(t("Play")))
            self.play_now.setToolTip(t("Play now"))
            self.play_now.setIcon(icons.icon("play", theme.color("onAccent", "#ffffff"), 14))
            self.enqueue.setText(self._caption(t("To the queue")))
            self.enqueue.setToolTip(t("Add to queue"))
            self.channel_label.hide()
            self.channel.setToolTip(t("Voice channel:").rstrip(":"))
            self.channel.setObjectName("channelPick")
            actions = QHBoxLayout()
            actions.setSpacing(10)
            actions.addWidget(self.channel, stretch=1)
            actions.addWidget(self.enqueue)
            actions.addWidget(self.play_now)
            for widget in (self.channel, self.enqueue, self.play_now):
                widget.setMinimumHeight(40)
            into.addLayout(actions)
        else:
            channel_row = QHBoxLayout()
            channel_row.addWidget(self.channel_label)
            channel_row.addWidget(self.channel, stretch=1)
            into.addLayout(channel_row)
            actions = QHBoxLayout()
            actions.addWidget(self.play_now)
            actions.addWidget(self.enqueue)
            actions.addStretch(1)
            into.addLayout(actions)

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
        into.addWidget(self.results_box)

    def _build_queue(self, into: QVBoxLayout) -> None:
        header = QHBoxLayout()
        header.setSpacing(14)
        title = t("Up next")
        header.addWidget(
            label(self._caption(title) if self.player else title, role="cardTitle", wrap=False)
        )
        self.queue_count = label(role="muted", wrap=False)
        header.addWidget(self.queue_count)
        header.addStretch(1)
        # Shuffle what waits (as /shuffle in Discord).
        self.shuffle_button = button("", kind="link")
        self.shuffle_button.setIcon(icons.icon("shuffle", theme.color("saveIcon", theme.MUTED), 16))
        self.shuffle_button.setToolTip(t("Shuffle the queue"))
        self.shuffle_button.setAccessibleName(t("Shuffle the queue"))
        self.shuffle_button.clicked.connect(self.shuffle_queue)
        self.shuffle_button.setVisible(False)
        header.addWidget(self.shuffle_button)
        # Repeat off, the track, the queue (as /loop in Discord), one click to the next.
        self.loop_button = button("", kind="link")
        self.loop_button.setCheckable(True)
        self.loop_button.clicked.connect(self.next_loop_mode)
        self.loop_button.setVisible(False)
        header.addWidget(self.loop_button)
        self._show_loop("off")
        # Take every waiting track out (the current one plays on).
        self.clear_button = button("", kind="link")
        self.clear_button.setIcon(icons.icon("trash", theme.color("saveIcon", theme.MUTED), 16))
        self.clear_button.setToolTip(t("Clear the queue"))
        self.clear_button.setAccessibleName(t("Clear the queue"))
        self.clear_button.clicked.connect(self.clear_queue)
        self.clear_button.setVisible(False)
        header.addWidget(self.clear_button)
        # Keep the queue as a playlist (the library saves it; see LibraryCard.save_queue_now).
        self.save_link = button(
            self._caption(t("Save as playlist")) if self.player else "", kind="link"
        )
        self.save_link.setIcon(icons.icon("heart", theme.color("saveIcon", theme.MUTED), 14))
        self.save_link.clicked.connect(self.save_requested)
        self.save_link.setVisible(False)
        header.addWidget(self.save_link)
        into.addLayout(header)
        self.queue_empty = label(t("The queue is empty."), role="muted")
        if self.player:
            # The card fills its column: say it in the middle, with what to do about it.
            self.queue_empty.setTextFormat(Qt.TextFormat.RichText)
            self.queue_empty.setText(
                '<div style="font-size: 36px;">♪</div>'
                f'<div style="font-size: 15px;">{html.escape(t("The queue is empty."))}</div>'
                + "<div>"
                + html.escape(t("Add a link or a song name, and it will play after this one."))
                + "</div>"
            )
            self.queue_empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.queue_empty.setSizePolicy(
                QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding
            )
        into.addWidget(self.queue_empty)
        self.queue_list = QueueList()
        self.queue_list.verticalScrollBar().valueChanged.connect(self._prefer_shown_covers)
        self.queue_list.moved.connect(self._queue_moved)
        self.queue_list.link_dropped.connect(self.add_link)
        into.addWidget(self.queue_list, stretch=1 if self.player else 0)
        self.queue_more = label(role="muted")
        into.addWidget(self.queue_more)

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
            waiting = [pending.done for pending in self._pending.values() if pending.done]
            self._pending.clear()
            for done in waiting:  # a save that waited for the whole queue keeps its start
                done(None)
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

    def fetch_queue(self, done: Callable[[list[TrackInfo] | None], None]) -> bool:
        """Ask the bot for the current track and the whole queue (the state has only its first
        QUEUE_LIMIT tracks); `done` gets them, or None if the bot could not send them."""
        if not self._hosting_here or self._state is None or self._busy(("queue",)):
            return False
        try:
            request_id = self.mailbox.send(RemoteRequest("queue"))
        except OSError:
            return False
        self._pending[request_id] = _Pending("queue", time.monotonic(), done=done)
        return True

    def shuffle_queue(self) -> bool:
        """Ask the bot to put the tracks waiting in a random order."""
        return self._send("shuffle")

    def next_loop_mode(self) -> bool:
        """Repeat off, then the track, then the queue, then off again."""
        state = self._state
        now = state.loop if state is not None else "off"
        sent = self._send("loop", query=_LOOP_NEXT.get(now, "off"))
        self._show_loop(now)  # the button shows what the bot says, not the click
        return sent

    def clear_queue(self) -> bool:
        """Ask the bot to take every waiting track out of the queue, after a yes."""
        state = self._state
        if state is None or not state.queued:
            return False
        if not self.confirm(t("Clear the queue? Tracks waiting: {count}", count=state.queued)):
            return False
        return self._send("clear")

    def add_link(self, link: str) -> bool:
        """A link dragged onto the window: into the queue, as if typed in the field."""
        if not self._hosting_here:
            self.result.show_result("error", self._hint or t("Start the music first."))
            return False
        if self._state is None:
            self.result.show_result("error", t("Waiting for the bot to come online…"))
            return False
        if self._busy(_PLAY_ACTIONS):
            self.result.show_result(
                "error", t("Wait a moment: the last track is still being added.")
            )
            return False
        return self._send("enqueue", query=link)

    def _show_loop(self, mode: str) -> None:
        button = self.loop_button
        on = mode != "off"
        shape = "repeat1" if mode == "track" else "repeat"
        button.setIcon(
            icons.icon(shape, theme.color("saveIcon", theme.MUTED), 16, checked=theme.ACCENT)
        )
        button.setChecked(on)
        tip = t(_LOOP_TIPS[mode if mode in _LOOP_TIPS else "off"])
        button.setToolTip(tip)
        button.setAccessibleName(tip)
        if button.property("lk") is not None:  # a drawn look paints it
            button.setProperty("lk_icon", shape)
            button.setProperty("lk_kind", "accent" if on else "plain")
            button.update()

    # ----- dragging a link onto the card -----

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if link_in(event.mimeData()) is not None:
            event.acceptProposedAction()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        if link_in(event.mimeData()) is not None:
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        if (link := link_in(event.mimeData())) is not None:
            event.acceptProposedAction()
            self.add_link(link)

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
        self._settle_seek()
        self._show_problem()
        for request_id, pending in list(self._pending.items()):
            reply = self.mailbox.take_reply(request_id)
            if reply is not None:
                del self._pending[request_id]
                self._answered(pending, reply)
                changed = True
            elif pending.action == "queue" and (
                time.monotonic() - pending.sent > QUEUE_REPLY_TIMEOUT_SECONDS
            ):
                del self._pending[request_id]
                if pending.done is not None:
                    pending.done(None)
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
        if pending.action == "queue":  # the one who asked shows what came of it
            if pending.done is not None:
                pending.done(list(reply.results) if reply.ok and reply.results else None)
            return
        if pending.action == "seek":
            if reply.ok and self._seek_target is not None:
                self._seek_answered_at = time.monotonic()
                self._settle_seek()
            else:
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
        if pending.action == "volume":
            self._send_volume()  # the level picked while this one was on its way
            if reply.ok:
                return
            if not self._busy(("volume",)):
                # Not applied, and nothing newer on its way: the slider goes back to the bot's
                # level, and the same level picked again is sent again.
                self._volume_target = None
                self._volume_sent = None
            # Otherwise a newer level just went out: the slider keeps it until the bot reports it.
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
            current = self._state.current if self._state is not None else None
            self._seek_track = current.id if current is not None else ""
            self._seek_answered_at = None
        self._show_progress()

    @property
    def volume_ready(self) -> bool:
        """Whether a volume set here reaches the bot now."""
        return self._hosting_here and self._state is not None

    def experiment_volume(self, value: int) -> bool:
        """Set the volume from the experimental lab: down at once, up step by step.

        False if the bot can't be reached from here now: the level is kept and sent (the
        same careful way) once it can.
        """
        value = max(0, min(100, int(value)))
        if not self.volume_ready:
            self._offline_volume = value
            self._ramp_target = None
            self._ramp.stop()
            self.volume.show_value(value)
            self.volume_label.setText(self._volume_text(value))
            return False
        self._offline_volume = None
        self._ramp_target = value
        self._ramp_on()
        if self._ramp_target is not None:
            self._ramp.start()
        return True

    @property
    def offline_volume(self) -> int | None:
        """The lab's level waiting for the bot (None: nothing waits)."""
        return self._offline_volume

    def forget_offline_volume(self) -> None:
        self._offline_volume = None
        self._show()

    @property
    def ramping(self) -> bool:
        """The lab's level is still on its way up."""
        return self._ramp_target is not None

    def _ramp_on(self) -> None:
        target = self._ramp_target
        if target is None or self.volume.dragging or not self.volume_ready:
            self._ramp_target = None
            self._ramp.stop()
            return
        level = experiment.ramp_step(self.volume.value(), target)
        self.volume.show_value(level)
        self.volume_label.setText(self._volume_text(level))
        self._want_volume(level)
        self._send_volume()
        if level == target:
            self._ramp_target = None
            self._ramp.stop()

    def _volume_moved(self, value: int) -> None:
        self.volume_label.setText(self._volume_text(value))
        if self.volume.dragging:
            self._want_volume(value)
            if not self._volume_timer.isActive():
                self._volume_timer.start()

    def _volume_picked(self, value: int) -> None:
        self._want_volume(value)
        self._send_volume()

    def _want_volume(self, value: int) -> None:
        self._volume_target = value
        self._volume_target_at = time.monotonic()

    def _send_volume(self) -> None:
        """Send the newest picked level; one at a time, the answer sends any newer one."""
        target = self._volume_target
        if target is None or target == self._volume_sent or self._busy(("volume",)):
            return
        if self._send("volume", value=float(target)):
            self._volume_sent = target

    def _shown_volume(self, state: RemoteState) -> int:
        """What the slider shows: the level picked here until the bot reports it."""
        target = self._volume_target
        if target is None:
            return state.volume
        waiting = self._busy(("volume",)) or self._volume_timer.isActive()
        held = time.monotonic() - self._volume_target_at < VOLUME_HOLD_SECONDS
        if self.volume.dragging or waiting or (held and state.volume != target):
            return target
        self._volume_target = None
        self._volume_sent = None
        return state.volume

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
        if self.player:
            self._draw_transport("play" if playing and paused else "pause")
        else:
            self.pause.setText("▶" if playing and paused else "⏸")
        self.pause.setToolTip(t("Resume") if playing and paused else t("Pause"))
        self.pause.setEnabled(ready and playing and not controls_busy)
        self.next.setEnabled(ready and playing and not controls_busy)
        has_previous = state is not None and state.has_previous
        self.previous.setEnabled(ready and has_previous and not controls_busy)
        self.volume.setEnabled(ready)
        waiting = self._offline_volume
        if ready and state is not None and waiting is not None:
            # start from the bot's own level, then go there step by step
            self.volume.show_value(state.volume)
            self.experiment_volume(waiting)
        elif waiting is not None:
            self.volume.show_value(waiting)
            self.volume_label.setText(self._volume_text(waiting))
        elif state is not None:
            volume = self._shown_volume(state)
            self.volume.show_value(volume)
            if not self.volume.dragging:
                self.volume_label.setText(self._volume_text(volume))
        if self.player:
            running = ready and playing and not paused
            for meter in self.vu:
                meter.set_active(running and self.meters.isVisible())
            self.lcd_line.setText("❚❚ PAUSE" if paused else "▶ PLAY")

        play_busy = self._busy(_PLAY_ACTIONS)
        for widget in (self.query, self.search, self.play_now, self.enqueue):
            widget.setEnabled(ready and not play_busy)
        for row in range(self.results_rows.count()):
            item = self.results_rows.itemAt(row)
            widget = item.widget() if item is not None else None
            if widget is not None:
                widget.setEnabled(ready and not play_busy)

        pick_channel = ready and state is not None and not state.in_voice
        self.channel_label.setVisible(pick_channel and not self.player)
        if self.player:
            # The row under the field always names the channel; it is picked only while the
            # bot is in none (once in one, the music goes there).
            # The look always shows the channel's place (greyed out until it can be picked).
            self.channel.setVisible(ready or getattr(self, "_lk_tuned", False))
            self.channel.setEnabled(pick_channel)
            if ready and state is not None and state.in_voice:
                self._show_joined_channel(state.channel)
        else:
            self.channel.setVisible(pick_channel)
        if pick_channel and state is not None:
            self._fill_channels(state)
        self._show_queue(state if ready else None)
        if not ready and not self._pending:
            self.result.show_result("", "")
        self.changed.emit()

    def _volume_text(self, value: int) -> str:
        return str(value) if isinstance(self.volume, drawn.Knob) else f"{value}%"

    def _draw_transport(self, pause_shape: str) -> None:
        """Draw the signs in each button's text color from the style sheet (it differs by skin)."""
        for name, widget, shape, size in (
            ("previous", self.previous, "previous", self._icon_sizes["previous"]),
            ("pause", self.pause, pause_shape, self._icon_sizes["pause"]),
            ("next", self.next, "next", self._icon_sizes["next"]),
        ):
            widget.ensurePolished()
            palette = widget.palette()
            color = palette.color(QPalette.ColorGroup.Active, QPalette.ColorRole.ButtonText)
            grey = palette.color(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText)
            key = (
                shape,
                color.name(QColor.NameFormat.HexArgb) + grey.name(QColor.NameFormat.HexArgb),
            )
            widget.setProperty("lk_icon", shape)
            if getattr(self, "_lk_tuned", False):
                widget.update()
                continue
            if self._icons.get(name) != key:
                self._icons[name] = key
                widget.setIcon(transport_icon(shape, color, size, grey))

    def _show_track(self, current: TrackInfo | None) -> None:
        self.track_card.setVisible(current is not None)
        if self.player:
            # The big cover stays; without a track, a big line and the hint under it say why.
            self.now_line.setVisible(current is None and bool(self.now_line.text()))
            self.idle_title.setVisible(current is None)
            self._has_track = current is not None
            self.eyebrow.setVisible(self.wide_now and not self._lcd and self._has_track)
        if current is None:
            self._set_cover("")
            return
        title = current.title.upper() if self._lcd else current.title
        if self.title.full_text() != title:
            self.title.set_full_text(title)
        channel_name = self._state.channel if self._state is not None else ""
        channel = t("channel {name}", name=channel_name) if self.player and channel_name else ""
        if self.player and self.wide_now and not self._lcd and not theme.decor("no_chip"):
            # The wide look names the channel above the title.
            self.channel_chip.setText(f"🔊 {channel_name}")
            self.channel_chip.setVisible(bool(channel_name))
            channel = ""
        elif self.player:
            self.channel_chip.hide()
        under = joined(current.uploader, channel, added_by(current))
        if self._lcd:
            under = under.upper()
        if self.uploader.full_text() != under:
            self.uploader.set_full_text(under)
        self.uploader.setVisible(bool(under))
        self._set_cover(current.thumbnail)
        self._show_progress()

    def position(self) -> float:
        """Where the current track is now, by the bot's last report and the clock since."""
        state = self._state
        if state is None or state.current is None:
            return 0.0
        if self._seek_target is not None:
            return self._seek_target
        return self._reported_position()

    def _reported_position(self) -> float:
        state = self._state
        if state is None or state.current is None:
            return 0.0
        position = state.position
        if state.moving and not state.paused:
            position += max(0.0, time.time() - state.updated)
        if state.current.duration:
            position = min(position, float(state.current.duration))
        return position

    def _show_problem(self) -> None:
        """Say which track the bot skipped and why (with chat posts off, nobody else does)."""
        state = self._state
        if state is None or not state.problem or state.problem_at <= self._problem_seen:
            return
        self._problem_seen = state.problem_at
        if time.time() - state.problem_at < PROBLEM_SHOW_SECONDS:
            self.result.show_result("error", state.problem)

    def _settle_seek(self) -> None:
        """Let the reports move the slider again once they show the seek (see SEEK_HOLD)."""
        if self._seek_target is None or self._seek_answered_at is None:
            return
        state = self._state
        current = state.current if state is not None else None
        if (
            current is None
            or current.id != self._seek_track
            or abs(self._reported_position() - self._seek_target) < SEEK_NEAR_SECONDS
            or time.monotonic() - self._seek_answered_at > SEEK_HOLD_SECONDS
        ):
            self._seek_target = self._seek_answered_at = None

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
        if self.player and theme.decor("remaining") and not live:
            self.total.setText("-" + clock(max(0.0, current.duration - position)))
        if getattr(self, "_lk_tuned", False):
            from .looks import tune as look_tune

            self.hero_frame.update()
            look_tune.spin(self)

    def _set_cover(self, url: str) -> None:
        if url == self._cover_url:
            return
        self._cover_url = url
        self.cover.setPixmap(QPixmap())
        self.cover.setText("♪")
        if getattr(self, "_lk_tuned", False):
            self.hero_frame.update()
        if url:
            self.covers.get(url, first=True)

    def _cover_loaded(self, url: str, data: bytes) -> None:
        if data and url in self._queue_covers:
            self._show_queue_cover(url, data)
        if url != self._cover_url or not data:
            return
        picture = QPixmap()
        if not picture.loadFromData(data):
            return
        self.cover.setText("")
        self.cover.setPixmap(square(picture, self._cover_size))
        if getattr(self, "_lk_tuned", False):
            self.hero_frame.update()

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
        if self.player:
            self.queue_count.setText(self._queue_summary(queued))
            self.save_link.setVisible(bool(self._queue) and state is not None)
        else:
            self.queue_count.setText(str(queued) if queued else "")
        self.shuffle_button.setVisible(state is not None and queued >= 2)
        self.clear_button.setVisible(state is not None and queued >= 1)
        self.loop_button.setVisible(state is not None and state.in_voice)
        free = not self._busy(_CONTROL_ACTIONS)  # one at a time: the others wait for its answer
        for widget in (self.shuffle_button, self.clear_button, self.loop_button):
            widget.setEnabled(free)
        if state is not None and not self._busy(("loop",)):
            self._show_loop(state.loop)
        hidden = queued - len(self._queue)
        self.queue_more.setText(t("And {count} more.", count=hidden) if hidden > 0 else "")
        self.queue_more.setVisible(hidden > 0)
        self.queue_list.setEnabled(state is not None)

    def _queue_summary(self, queued: int) -> str:
        """ "Tracks: 14 · 54 min", with the length only when every track's length is known."""
        if not queued:
            return ""
        whole = len(self._queue) == queued and all(
            track.duration and not track.is_live for track in self._queue
        )
        if whole:
            minutes = max(1, round(sum(track.duration for track in self._queue) / 60))
            return t("Tracks: {count} · {minutes} min", count=queued, minutes=minutes)
        return t("Tracks: {count}", count=queued)

    def _draw_queue(self) -> None:
        self.queue_list.clear()
        self._queue_covers = {}
        for number, track in enumerate(self._queue, start=1):
            row = QueueRow(number, track, cover=self.player)
            if row.cover is not None and is_web_address(track.thumbnail):
                self._queue_covers.setdefault(track.thumbnail, []).append(row.cover)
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
        self._fit_queue()
        for url in list(self._queue_covers):
            data = self.covers.cached(url)
            if data is not None:
                self._show_queue_cover(url, data)
            else:
                self.covers.get(url)
        self._prefer_shown_covers()

    def _prefer_shown_covers(self) -> None:
        """The covers of the queue rows on the screen go first (after a scroll, too)."""
        shown: list[str] = []
        area = self.queue_list.viewport().rect()
        for index in range(self.queue_list.count()):
            item = self.queue_list.item(index)
            row = self.queue_list.itemWidget(item)
            if not isinstance(row, QueueRow) or not row.track.thumbnail:
                continue
            if self.queue_list.visualItemRect(item).intersects(area):
                shown.append(row.track.thumbnail)
        self.covers.prefer(shown)

    def _fit_queue(self) -> None:
        """The queue list's height: as tall as its rows (up to QUEUE_VISIBLE_ROWS, then they
        scroll); in the player's two columns at least QUEUE_LEAST_ROWS and as tall as the
        column lets it be."""
        if getattr(self, "_lk_tuned", False):
            from .looks import tune as look_tune

            look_tune.arranged(self)
            return
        if not self._queue:
            return
        row_height = self.queue_list.sizeHintForRow(0)
        frame = 2 * self.queue_list.frameWidth() + 8  # the padding in the style sheet
        if self.player and self.wide_now:
            rows = min(len(self._queue), QUEUE_LEAST_ROWS)
            self.queue_list.setMinimumHeight(rows * row_height + frame)
            self.queue_list.setMaximumHeight(UNLIMITED)
        else:
            rows = min(len(self._queue), QUEUE_VISIBLE_ROWS)
            self.queue_list.setFixedHeight(rows * row_height + frame)

    def _show_queue_cover(self, url: str, data: bytes) -> None:
        picture = QPixmap()
        if not picture.loadFromData(data):
            return
        small = square(picture, QUEUE_COVER_SIZE)
        for cover in self._queue_covers.get(url, []):
            cover.setText("")
            cover.setPixmap(small)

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

    def _show_joined_channel(self, name: str) -> None:
        shown = self.channel.count() == 1 and self.channel.itemData(0) is None
        if shown and self.channel.itemText(0) == name:
            return
        self.channel.blockSignals(True)
        self.channel.clear()
        self.channel.addItem(icons.icon("speaker", theme.MUTED, 14), name, None)
        self.channel.blockSignals(False)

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
