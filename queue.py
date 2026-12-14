"""Track queue of a single guild, with the tracks played before."""

import asyncio
import random
from collections import deque
from collections.abc import Iterable

from .tracks import Track

# How many played tracks "previous" can go back through.
HISTORY_SIZE = 50


class QueueFullError(Exception):
    pass


class TrackQueue:
    """FIFO queue with an awaitable get() plus the list operations a music queue needs."""

    def __init__(self, max_size: int) -> None:
        self.max_size = max_size
        self._items: deque[Track] = deque()
        self._not_empty = asyncio.Event()
        # Tracks that have been played, the latest last.
        self._history: deque[Track] = deque(maxlen=HISTORY_SIZE)

    def __len__(self) -> int:
        return len(self._items)

    @property
    def free_slots(self) -> int:
        return max(0, self.max_size - len(self._items))

    def snapshot(self) -> list[Track]:
        return list(self._items)

    def peek(self) -> Track | None:
        return self._items[0] if self._items else None

    def add(self, track: Track) -> int:
        """Append a track and return its 1-based position."""
        if not self.free_slots:
            raise QueueFullError
        self._items.append(track)
        self._not_empty.set()
        return len(self._items)

    def add_many(self, tracks: Iterable[Track]) -> int:
        """Append as many tracks as fit and return how many were added."""
        added = 0
        for track in tracks:
            if not self.free_slots:
                break
            self._items.append(track)
            added += 1
        if added:
            self._not_empty.set()
        return added

    def add_front(self, tracks: Iterable[Track]) -> int:
        """Put tracks first in line, keeping their order; returns how many fit."""
        fitting = list(tracks)[: self.free_slots]
        for track in reversed(fitting):
            self._items.appendleft(track)
        if fitting:
            self._not_empty.set()
        return len(fitting)

    def put_front(self, track: Track) -> None:
        """Put a track first in line (used to repeat a track); ignores the size limit."""
        self._items.appendleft(track)
        self._not_empty.set()

    async def get(self) -> Track:
        while not self._items:
            self._not_empty.clear()
            await self._not_empty.wait()
        return self._items.popleft()

    def remove(self, index: int) -> Track:
        """Remove the track at a 0-based index."""
        if not 0 <= index < len(self._items):
            raise IndexError(index)
        track = self._items[index]
        del self._items[index]
        return track

    def discard(self, track: Track) -> bool:
        """Take this very track out of the queue, if it waits there; True if it did."""
        for index, item in enumerate(self._items):
            if item is track:
                del self._items[index]
                return True
        return False

    def find(self, track_id: str, hint: int = 0) -> int:
        """The 0-based index of a track by its id (the hint is checked first), or -1."""
        if 0 <= hint < len(self._items) and self._items[hint].id == track_id:
            return hint
        for index, track in enumerate(self._items):
            if track.id == track_id:
                return index
        return -1

    def move(self, index: int, to: int) -> Track:
        """Move the track at a 0-based index to another position (clamped to the queue)."""
        track = self.remove(index)
        self._items.insert(max(0, min(to, len(self._items))), track)
        return track

    def shuffle(self) -> None:
        items = list(self._items)
        random.shuffle(items)
        self._items = deque(items)

    # ----- played tracks -----

    @property
    def has_history(self) -> bool:
        return bool(self._history)

    def remember(self, track: Track) -> None:
        """Note a track that has been played, for "previous"."""
        self._history.append(track)

    def take_previous(self) -> Track | None:
        """The last played track, removed from the history."""
        return self._history.pop() if self._history else None

    def clear(self) -> int:
        count = len(self._items)
        self._items.clear()
        return count
