"""Recently played tracks and saved playlists under the playback card, one click to start."""

import random
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..core.i18n import t
from ..host.library import FILE_NAME, NAME_LIMIT, PLAYLISTS_LIMIT, Library, Playlist
from ..host.remote import TRACKS_LIMIT, TrackInfo
from . import icons, looks, theme
from .covers import is_web_address
from .playback import ElidedLabel, PlaybackPanel, added_by, joined, square, track_length
from .widgets import UNLIMITED, Card, ResultLabel, button, label

LIST_HEIGHT = 300
GROWING_LIST_LEAST = 104  # about two rows
ROW_COVER_SIZE = 40


def _ask_name(parent: QWidget, suggested: str) -> str | None:
    text, ok = QInputDialog.getText(
        parent, t("Save as playlist"), t("Playlist name:"), text=suggested
    )
    return text.strip() if ok and text.strip() else None


def _confirm(parent: QWidget, question: str) -> bool:
    answer = QMessageBox.question(parent, t("Saved playlists"), question)
    return answer == QMessageBox.StandardButton.Yes


def shuffled(tracks: list[TrackInfo]) -> list[TrackInfo]:
    """The same tracks in a random order."""
    mixed = list(tracks)
    random.shuffle(mixed)
    return mixed


class _List(QScrollArea):
    """Rows that scroll inside the card once there are many of them."""

    def __init__(self, *, grow: bool = False) -> None:
        super().__init__()
        # `grow`: the list may take more height than its rows when the card has room (the
        # player look fills the column with it); otherwise it is as tall as the rows.
        self.grow = grow
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        content = QWidget()
        content.setObjectName("card-content")
        content.setStyleSheet("QWidget#card-content { background: transparent; }")
        self.rows = QVBoxLayout(content)
        self.rows.setContentsMargins(0, 0, 6, 0)
        self.rows.setSpacing(8)
        self.rows.addStretch(1)
        self._content = content
        self.setWidget(content)
        self.setStyleSheet("QScrollArea { background: transparent; }")

    def clear(self) -> None:
        while self.rows.count() > 1:
            item = self.rows.takeAt(0)
            if item is not None and (widget := item.widget()) is not None:
                widget.hide()  # at once: the deletion waits for the event loop
                widget.deleteLater()

    def add(self, widget: QWidget) -> None:
        self.rows.insertWidget(self.rows.count() - 1, widget)
        # A row added to a list on screen would show only later, after fit() measured the
        # rows without it (and the list would shrink to nothing): show it now.
        widget.show()

    def fit(self) -> None:
        """As tall as the rows, up to LIST_HEIGHT; beyond that the rows scroll."""
        self._content.adjustSize()
        height = min(self._content.sizeHint().height(), LIST_HEIGHT)
        if self.grow:
            # Two rows at least; the column gives it the rest of its height.
            self.setMinimumHeight(min(height, GROWING_LIST_LEAST))
            self.setMaximumHeight(UNLIMITED)
        else:
            self.setFixedHeight(height)

    def widgets(self) -> list[QWidget]:
        found: list[QWidget] = []
        for index in range(self.rows.count()):
            item = self.rows.itemAt(index)
            if item is not None and (widget := item.widget()) is not None:
                found.append(widget)
        return found


def _upper(text: str) -> str:
    return text.upper() if theme.decor("upper") else text


class LibraryCard(Card):
    """Recently played tracks and saved playlists; both start with one click."""

    counts_changed = Signal()  # how many tracks or playlists there are changed

    def __init__(self, panel: PlaybackPanel, folder: Path) -> None:
        # The player look shows only the two tabs, like a music app.
        self.player = panel.player
        super().__init__(None if self.player else t("Recently played and saved"))
        self.panel = panel
        # Covers waiting for their picture, by address, for each of the two lists.
        self._covers: dict[str, dict[str, list[QLabel]]] = {"history": {}, "saved": {}}
        panel.covers.loaded.connect(self._cover_loaded)
        self.library = Library(folder)
        # Dialogs are attributes so that tests can answer them.
        self.ask_name: Callable[[str], str | None] = lambda suggested: _ask_name(self, suggested)
        self.confirm: Callable[[str], bool] = lambda question: _confirm(self, question)
        self._buttons: list[QPushButton] = []  # what is disabled while nothing can be sent

        switch = QHBoxLayout()
        switch.setSpacing(2)
        self._tabs = QButtonGroup(self)
        if self.player:
            self.history_tab = button(_upper(t("Recent")), kind="tab")
            self.saved_tab = button(_upper(t("Playlists")), kind="tab")
        else:
            self.history_tab = button(t("Recently played"), kind="lang")
            self.saved_tab = button(t("Saved playlists"), kind="lang")
        for index, tab in enumerate((self.history_tab, self.saved_tab)):
            tab.setCheckable(True)
            self._tabs.addButton(tab, index)
            switch.addWidget(tab)
        switch.addStretch(1)
        self.clear_history = (
            button(t("Clear"), kind="link")
            if self.player
            else button(t("Clear history"), kind="link")
        )
        self.clear_history.clicked.connect(self._clear_history)
        if self.player:
            switch.addWidget(self.clear_history)
        self.body.addLayout(switch)

        self.pages = QStackedWidget()
        self.pages.addWidget(self._build_history())
        self.pages.addWidget(self._build_saved())
        # In the player look the card fills the column: the lists take the height, and a
        # note about an empty list stands in the middle.
        self.body.addWidget(self.pages, stretch=1 if self.player else 0)
        if self.player:
            for note in (self.history_empty, self.saved_empty):
                note.setAlignment(Qt.AlignmentFlag.AlignCenter)
                note.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        self.result = ResultLabel()
        self.body.addWidget(self.result)

        self._tabs.idClicked.connect(self._tab_picked)
        self.history_tab.setChecked(True)
        panel.changed.connect(self._panel_changed)
        self._draw_history()
        self._draw_saved()
        self._panel_changed()

    # ----- building -----

    def _build_history(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        self.history_empty = label(
            t("Tracks played through this computer will show up here."), role="muted"
        )
        layout.addWidget(self.history_empty)
        self.history_list = _List(grow=self.player)
        layout.addWidget(self.history_list)
        if not self.player:
            footer = QHBoxLayout()
            footer.addStretch(1)
            footer.addWidget(self.clear_history)
            layout.addLayout(footer)
        return page

    def _build_saved(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        top = QHBoxLayout()
        self.save_queue = button(t("Save what plays as a playlist"))
        self.save_queue.setToolTip(t("The current track and the queue after it"))
        self.save_queue.clicked.connect(self.save_queue_now)
        top.addWidget(self.save_queue)
        top.addStretch(1)
        layout.addLayout(top)
        self.saved_empty = label(
            t("No saved playlists yet. Start some music, then save it here."), role="muted"
        )
        layout.addWidget(self.saved_empty)
        self.saved_list = _List(grow=self.player)
        layout.addWidget(self.saved_list)
        return page

    def _row(
        self,
        title: str,
        details: str,
        actions: list[QPushButton],
        cover_url: str = "",
        covers: dict[str, list[QLabel]] | None = None,
    ) -> QWidget:
        row = QWidget()
        row.setObjectName("libraryRow")
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12 if self.player else 8)
        if self.player:
            cover = QLabel("♪")
            cover.setObjectName("smallCover")
            cover.setFixedSize(ROW_COVER_SIZE, ROW_COVER_SIZE)
            cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(cover)
            if covers is not None and is_web_address(cover_url):
                covers.setdefault(cover_url, []).append(cover)
        names = QVBoxLayout()
        names.setSpacing(0)
        names.addWidget(ElidedLabel(title))
        if details:
            names.addWidget(ElidedLabel(details, role="muted"))
        layout.addLayout(names, stretch=1)
        for action in actions:
            layout.addWidget(action)
        if self.player and looks.current() is not None:
            from .looks import tune as look_tune

            look_tune.library_row(row, actions)
        return row

    def _play_buttons(
        self, tracks: Callable[[], list[TrackInfo]], *, shuffle: bool = False
    ) -> list[QPushButton]:
        """Play now and add to the queue; with `shuffle`, also play in a random order."""
        if self.player:
            # Round icon buttons, like a music app: play now, and add to the queue.
            play, add = button("", kind="round"), button("", kind="round")
            color = theme.color("roundIcon", theme.color("text"))
            play.setIcon(icons.icon("play", color, 12))
            add.setIcon(icons.icon("plus", color, 14))
            play.setProperty("lk_icon", "play")
            add.setProperty("lk_icon", "plus")
            for widget in (play, add):
                widget.setFixedSize(30, 30)
                widget.setCursor(Qt.CursorShape.PointingHandCursor)
        else:
            play = button(t("Play"))
            add = button(t("Add"))
        play.setToolTip(t("Play now"))
        play.clicked.connect(lambda: self._play(tracks(), now=True))
        add.setToolTip(t("Add to queue"))
        add.clicked.connect(lambda: self._play(tracks(), now=False))
        made = [play, add]
        if shuffle:
            if self.player:
                mixed = button("", kind="round")
                mixed.setIcon(
                    icons.icon("shuffle", theme.color("roundIcon", theme.color("text")), 14)
                )
                mixed.setFixedSize(30, 30)
                mixed.setProperty("lk_icon", "shuffle")
                mixed.setCursor(Qt.CursorShape.PointingHandCursor)
            else:
                mixed = button(t("Shuffle"))
            mixed.setToolTip(t("Play now in a random order"))
            mixed.setAccessibleName(t("Play now in a random order"))
            mixed.clicked.connect(lambda: self._play(shuffled(tracks()), now=True))
            made.insert(1, mixed)
        self._buttons += made
        return made

    # ----- drawing -----

    def set_folder(self, folder: Path) -> None:
        if folder / FILE_NAME != self.library.path:
            self.library = Library(folder)
            self._draw_history()
            self._draw_saved()

    def _draw_history(self) -> None:
        self._forget_buttons(self.history_list)
        self.history_list.clear()
        covers = self._covers["history"] = {}
        for track in self.library.history:
            details = joined(track.uploader, track_length(track), added_by(track))
            buttons = self._play_buttons(lambda track=track: [track])
            self.history_list.add(
                self._row(track.title or track.url, details, buttons, track.thumbnail, covers)
            )
        self.history_list.fit()
        has_history = bool(self.library.history)
        self.history_empty.setVisible(not has_history)
        self.history_list.setVisible(has_history)
        self._show_clear()
        self._enable()
        self._load_covers()
        self.counts_changed.emit()

    def _draw_saved(self) -> None:
        self._forget_buttons(self.saved_list)
        self.saved_list.clear()
        covers = self._covers["saved"] = {}
        for playlist in self.library.playlists:
            buttons = self._play_buttons(
                lambda playlist=playlist: list(playlist.tracks), shuffle=True
            )
            delete = button("✕", kind="icon")
            delete.setToolTip(t("Delete the playlist"))
            delete.clicked.connect(lambda _checked=False, p=playlist: self._delete(p))
            details = t("Tracks: {count}", count=len(playlist.tracks))
            cover = next((track.thumbnail for track in playlist.tracks if track.thumbnail), "")
            row = self._row(playlist.name, details, [*buttons, delete], cover, covers)
            self.saved_list.add(row)
        self.saved_list.fit()
        has_saved = bool(self.library.playlists)
        self.saved_empty.setVisible(not has_saved)
        self.saved_list.setVisible(has_saved)
        self._enable()
        self._load_covers()
        self.counts_changed.emit()

    def _tab_picked(self, index: int) -> None:
        self.pages.setCurrentIndex(index)
        self._show_clear()

    def _show_clear(self) -> None:
        on_history = not self.player or self.pages.currentIndex() == 0
        self.clear_history.setVisible(bool(self.library.history) and on_history)

    def show_tab(self, name: str) -> None:
        """Open the recent tracks ("history") or the saved playlists ("saved")."""
        tab = self.saved_tab if name == "saved" else self.history_tab
        tab.setChecked(True)
        self._tab_picked(1 if name == "saved" else 0)

    def history_count(self) -> int:
        return len(self.library.history)

    def playlist_count(self) -> int:
        return len(self.library.playlists)

    def _load_covers(self) -> None:
        for url in {url for covers in self._covers.values() for url in covers}:
            data = self.panel.covers.cached(url)
            if data is not None:
                self._cover_loaded(url, data)
            else:
                self.panel.covers.get(url)

    def _cover_loaded(self, url: str, data: bytes) -> None:
        labels = [cover for covers in self._covers.values() for cover in covers.get(url, [])]
        if not labels:
            return
        picture = QPixmap()
        if not picture.loadFromData(data):
            return
        small = square(picture, ROW_COVER_SIZE)
        for cover in labels:
            cover.setText("")
            cover.setPixmap(small)

    def _forget_buttons(self, rows: _List) -> None:
        inside = {id(widget) for widget in rows.widgets()}
        self._buttons = [
            widget for widget in self._buttons if id(widget.parentWidget()) not in inside
        ]

    def _enable(self) -> None:
        can_play = self.panel.can_play
        for widget in self._buttons:
            widget.setEnabled(can_play)
        self.save_queue.setEnabled(bool(self.panel.playing_tracks()))

    def history_rows(self) -> list[QWidget]:
        return self.history_list.widgets()

    def saved_rows(self) -> list[QWidget]:
        return self.saved_list.widgets()

    # ----- the user's moves and the bot's -----

    def _panel_changed(self) -> None:
        current = self.panel.current
        try:
            recorded = current is not None and self.library.record(current)
        except OSError as error:
            # The track is in the list in memory and goes into the file with the next one.
            self.result.show_result("error", t("Could not save: {error}", error=error))
            recorded = True
        if recorded:
            self._draw_history()
        else:
            self._enable()

    def _play(self, tracks: list[TrackInfo], *, now: bool) -> None:
        self.result.show_result("", "")
        self.panel.play_tracks(tracks, now=now)

    def _clear_history(self) -> None:
        if self.confirm(t("Clear the list of recently played tracks?")):
            try:
                self.library.clear_history()
            except OSError as error:
                self.result.show_result("error", t("Could not save: {error}", error=error))
            self._draw_history()

    def save_queue_now(self) -> None:
        tracks = self.panel.playing_tracks()
        if not tracks:
            self.result.show_result("error", t("Nothing is playing to save."))
            return
        total = max(self.panel.playing_count(), len(tracks))
        if total > len(tracks):
            # The bot reports only the start of a long queue: ask it for the whole of it.
            started = self.panel.fetch_queue(lambda whole: self._save_queue(whole, tracks, total))
            if started:
                self.result.show_result("busy", t("Getting the whole queue…"))
                return
        self._save_queue(tracks, tracks, total)

    def _save_queue(
        self, whole: list[TrackInfo] | None, start: list[TrackInfo], counted: int
    ) -> None:
        """Save what plays: `whole` from the bot, or (a bot that could not send it) `start` of
        the `counted` tracks."""
        self.result.show_result("", "")
        tracks = whole if whole else start
        # The bot's whole queue is the count; otherwise the state's count of what waits.
        total = len(whole) if whole else max(counted, len(start))
        question = ""
        if whole is None and total > len(tracks):
            question = t(
                "Only the first {count} of {total} tracks can be saved: the bot reports "
                "the start of a long queue. Save them?",
                count=len(tracks),
                total=total,
            )
        elif len(tracks) > TRACKS_LIMIT:
            question = t(
                "A playlist holds up to {limit} tracks. Save the first {limit} of {total}?",
                limit=TRACKS_LIMIT,
                total=len(tracks),
            )
        if question and not self.confirm(question):
            return
        name = (self.ask_name(tracks[0].title[:NAME_LIMIT]) or "")[:NAME_LIMIT].strip()
        if not name:
            return
        # (the name is cut to its kept length first: a longer one that starts like a saved
        # playlist's name would replace that playlist without asking)
        replacing = self.library.find(name) is not None
        if replacing and not self.confirm(
            t("A playlist named “{name}” already exists. Replace it?", name=name)
        ):
            return
        if not replacing and len(self.library.playlists) >= PLAYLISTS_LIMIT:
            self.result.show_result(
                "error", t("You can keep up to {count} playlists.", count=PLAYLISTS_LIMIT)
            )
            return
        try:
            playlist = self.library.save_playlist(name, tracks)
        except (OSError, ValueError) as error:
            self.result.show_result("error", t("Could not save: {error}", error=error))
            return
        self._draw_saved()
        self.saved_tab.click()
        if total > len(playlist.tracks):
            text = t(
                "Saved “{name}”, tracks: {count} of {total}.",
                name=playlist.name,
                count=len(playlist.tracks),
                total=total,
            )
        else:
            text = t(
                "Saved “{name}”, tracks: {count}.", name=playlist.name, count=len(playlist.tracks)
            )
        self.result.show_result("ok", text)

    def _delete(self, playlist: Playlist) -> None:
        if self.confirm(t("Delete the playlist “{name}”?", name=playlist.name)):
            try:
                self.library.delete_playlist(playlist.name)
            except OSError as error:
                self.result.show_result("error", t("Could not save: {error}", error=error))
            self._draw_saved()
