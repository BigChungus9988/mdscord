"""Track covers for the playback card, downloaded in the background and kept for a while."""

import threading
import urllib.request
from collections import OrderedDict
from collections.abc import Callable
from urllib.parse import urlparse

from PySide6.QtCore import QObject, Signal

# Covers are small pictures; anything bigger is not a cover.
MAX_COVER_BYTES = 2 * 1024 * 1024
FETCH_TIMEOUT_SECONDS = 10
CACHE_SIZE = 30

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
    """Ask for a cover with get(); `loaded` brings its bytes (empty when it could not be had)."""

    loaded = Signal(str, bytes)
    _arrived = Signal(str, bytes)  # from the download thread

    def __init__(self, fetch: Fetch = fetch_cover, start: Start = _in_thread) -> None:
        super().__init__()
        self._fetch = fetch
        self._start = start
        self._cache: OrderedDict[str, bytes] = OrderedDict()
        self._loading: set[str] = set()
        # The loader lives in the window's thread, so this runs there, not in the download one.
        self._arrived.connect(self._done)

    def cached(self, url: str) -> bytes | None:
        data = self._cache.get(url)
        if data is not None:
            self._cache.move_to_end(url)
        return data

    def get(self, url: str) -> None:
        if not is_web_address(url):
            self.loaded.emit(url, b"")
            return
        if (data := self.cached(url)) is not None:
            self.loaded.emit(url, data)
            return
        if url in self._loading:
            return
        self._loading.add(url)

        def work() -> None:
            try:
                data = self._fetch(url)
            except Exception:  # no cover is fine, whatever the reason
                data = b""
            self._arrived.emit(url, data)

        self._start(work)

    def _done(self, url: str, data: bytes) -> None:
        self._loading.discard(url)
        if data:
            self._cache[url] = data
            while len(self._cache) > CACHE_SIZE:
                self._cache.popitem(last=False)
        self.loaded.emit(url, data)
