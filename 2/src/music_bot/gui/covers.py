"""Track covers for the playback card, downloaded in the background and kept for a while."""

import threading
import urllib.request
from collections import OrderedDict, deque
from collections.abc import Callable, Iterable
from urllib.parse import urlparse

from PySide6.QtCore import QObject, Signal

# Covers are small pictures; anything bigger is not a cover.
MAX_COVER_BYTES = 2 * 1024 * 1024
FETCH_TIMEOUT_SECONDS = 10
# Enough for the queue the window shows (50), the recent tracks (100) and the playlists.
CACHE_SIZE = 240
# Downloads at a time; the rest wait their turn, the rows on the screen first.
MAX_DOWNLOADS = 4

Fetch = Callable[[str], bytes]
Start = Callable[[Callable[[], None]], None]


def fetch_cover(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "music-bot"})
    with urllib.request.urlopen(request, timeout=FETCH_TIMEOUT_SECONDS) as response:
        data = response.read(MAX_COVER_BYTES + 1)
    if len(data) > MAX_COVER_BYTES:
        raise ValueError("the picture is too big")
    return data


def _in_thread(work: Callable[[], None]) -> None:
    threading.Thread(target=work, name="cover", daemon=True).start()


def is_web_address(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


class CoverLoader(QObject):
    """Ask for a cover with get(); `loaded` brings its bytes (empty when it could not be had).

    At most MAX_DOWNLOADS run at once (a long queue used to start one download per row, and
    the picture server turned many of them away); the others wait in line.
    """

    loaded = Signal(str, bytes)
    _arrived = Signal(str, bytes)  # from the download thread

    def __init__(self, fetch: Fetch = fetch_cover, start: Start = _in_thread) -> None:
        super().__init__()
        self._fetch = fetch
        self._start = start
        self._cache: OrderedDict[str, bytes] = OrderedDict()
        self._loading: set[str] = set()  # waiting or downloading
        self._waiting: deque[str] = deque()
        self._running = 0
        # The loader lives in the window's thread, so this runs there, not in the download one.
        self._arrived.connect(self._done)

    def cached(self, url: str) -> bytes | None:
        data = self._cache.get(url)
        if data is not None:
            self._cache.move_to_end(url)
        return data

    def get(self, url: str, *, first: bool = False) -> None:
        """Load this cover; `first`: before the ones already waiting (the big cover)."""
        if not is_web_address(url):
            self.loaded.emit(url, b"")
            return
        if (data := self.cached(url)) is not None:
            self.loaded.emit(url, data)
            return
        if url in self._loading:
            if first:
                self.prefer([url])
            return
        self._loading.add(url)
        if first:
            self._waiting.appendleft(url)
        else:
            self._waiting.append(url)
        self._pump()

    def prefer(self, urls: Iterable[str]) -> None:
        """Move these waiting covers (the rows on the screen now) to the front of the line."""
        for url in reversed(list(urls)):
            if url in self._waiting:
                self._waiting.remove(url)
                self._waiting.appendleft(url)

    @property
    def waiting(self) -> int:
        return len(self._waiting)

    def _pump(self) -> None:
        while self._running < MAX_DOWNLOADS and self._waiting:
            url = self._waiting.popleft()
            self._running += 1

            def work(url: str = url) -> None:
                try:
                    data = self._fetch(url)
                except Exception:  # no cover is fine, whatever the reason
                    data = b""
                self._arrived.emit(url, data)

            self._start(work)

    def _done(self, url: str, data: bytes) -> None:
        self._running = max(0, self._running - 1)
        self._loading.discard(url)
        if data:
            self._cache[url] = data
            while len(self._cache) > CACHE_SIZE:
                self._cache.popitem(last=False)
        self.loaded.emit(url, data)
        self._pump()
