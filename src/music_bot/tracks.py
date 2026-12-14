"""Track and stream data models."""

import time
import uuid
from dataclasses import dataclass, field

# YouTube stream URLs live about 6 hours; refresh them well before that.
STREAM_TTL = 60 * 60
# requester_id of tracks added from the window on the hosting computer, not by a Discord user.
REMOTE_REQUESTER = 0


@dataclass(frozen=True, slots=True)
class StreamInfo:
    """A direct media URL that FFmpeg can read."""

    url: str
    acodec: str | None = None
    http_headers: dict[str, str] = field(default_factory=dict)
    # Unix time when the URL starts working: YouTube makes you wait out the pre-roll ad.
    available_at: float | None = None

    def seconds_until_available(self) -> float:
        if self.available_at is None:
            return 0.0
        return max(0.0, self.available_at - time.time())


@dataclass(slots=True, eq=False)
class Track:
    """A track in the queue. Its stream URL is resolved lazily, shortly before playback."""

    title: str
    url: str
    requester_id: int
    duration: int | None = None
    uploader: str | None = None
    thumbnail: str | None = None
    is_live: bool = False
    # Who added it, as the window shows it: a Discord username, or the name typed in the window.
    added_by: str = ""
    stream: StreamInfo | None = field(default=None, repr=False)
    resolved_at: float = field(default=0.0, repr=False)
    # Tells this track apart from others in the queue (for the window's reorder and remove).
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12], repr=False)

    def has_fresh_stream(self) -> bool:
        return self.stream is not None and time.monotonic() - self.resolved_at < STREAM_TTL

    def set_stream(self, stream: StreamInfo) -> None:
        self.stream = stream
        self.resolved_at = time.monotonic()
