"""YouTube cookies taken from Firefox and kept encrypted for this Windows account.

Firefox keeps its cookies in a SQLite database in the profile folder. This module reads that
database into memory (it never copies it to disk), keeps only YouTube's cookies and saves them
encrypted with Windows (DPAPI, see dpapi.py) to one file in the project folder. The bot decrypts
the file in memory when it starts; no readable cookies file is ever written.

Chrome and Edge are not supported: since 2024 they encrypt cookies so that only the browser
itself can read them on Windows.
"""

import json
import os
import sqlite3
import struct
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from ..core.i18n import t
from . import dpapi

SAVED_COOKIES_FILE = "youtube-cookies.dpapi"
BROWSER = "Firefox"

_MAGIC = b"MUSICBOT-YT-COOKIES 1\n"  # what the file starts with, before the encrypted part
_DOMAIN = "youtube.com"
# Present only while someone is signed in to YouTube.
_SIGN_IN_COOKIES = frozenset({"LOGIN_INFO", "SAPISID", "__Secure-1PAPISID", "__Secure-3PAPISID"})
_FIREFOX_ROOTS = (
    R"%APPDATA%\Mozilla\Firefox\Profiles",
    # Firefox from the Microsoft Store
    R"%LOCALAPPDATA%\Packages\Mozilla.Firefox_n80bbvh6b1yt2\LocalCache\Roaming\Mozilla\Firefox\Profiles",
)
# Firefox 142 (database version 16) started keeping expiry times in milliseconds.
_MILLISECONDS_SINCE_SCHEMA = 16


class CookieError(Exception):
    """Cookies could not be taken, saved or read. The message is for the user."""


@dataclass(frozen=True)
class Cookie:
    host: str
    name: str
    value: str
    path: str
    expires: int  # seconds since 1970, 0 for a cookie that ends with the browser session
    secure: bool


@dataclass(frozen=True)
class SavedCookies:
    browser: str
    taken: datetime  # aware, UTC
    count: int


Protect = Callable[[bytes], bytes]


# --- Reading Firefox ---------------------------------------------------------------------------


def firefox_roots() -> list[Path]:
    """Folders where Firefox keeps its profiles on Windows."""
    return [Path(os.path.expandvars(root)) for root in _FIREFOX_ROOTS]


def find_firefox_database(roots: Iterable[Path]) -> Path | None:
    """The cookies database of the Firefox profile used last."""
    found: list[tuple[float, Path]] = []
    for root in roots:
        for pattern in ("cookies.sqlite", "*/cookies.sqlite"):
            for database in root.glob(pattern):
                wal = database.with_name(database.name + "-wal")
                times = [database.stat().st_mtime]
                if wal.is_file():
                    times.append(wal.stat().st_mtime)
                found.append((max(times), database))
    return max(found)[1] if found else None


def _checksum(data: bytes, s0: int, s1: int, order: str) -> tuple[int, int]:
    words = struct.unpack(f"{order}{len(data) // 4}I", data)
    for i in range(0, len(words), 2):
        s0 = (s0 + words[i] + s1) & 0xFFFFFFFF
        s1 = (s1 + words[i + 1] + s0) & 0xFFFFFFFF
    return s0, s1


def apply_wal(database: bytes, wal: bytes) -> bytes:
    """The database with the committed changes from its write-ahead log applied.

    While Firefox runs, its newest cookies (a sign-in a minute ago) are often only in the
    "-wal" file next to the database. SQLite cannot open that log in memory, so its committed
    pages are copied in here. Frames that are torn, stale or not committed are left out.
    """
    if len(wal) < 32 or len(database) < 100:
        return database
    magic, _version, page_size, _seq, salt1, salt2, c1, c2 = struct.unpack(">8I", wal[:32])
    order = {0x377F0682: "<", 0x377F0683: ">"}.get(magic)
    db_page_size = int.from_bytes(database[16:18], "big")
    db_page_size = 65536 if db_page_size == 1 else db_page_size
    if order is None or page_size != db_page_size:
        return database
    checksum = _checksum(wal[:24], 0, 0, order)
    if checksum != (c1, c2):
        return database

    committed: dict[int, bytes] = {}
    pending: dict[int, bytes] = {}
    size = 0
    offset = 32
    while offset + 24 + page_size <= len(wal):
        header = wal[offset : offset + 24]
        page = wal[offset + 24 : offset + 24 + page_size]
        number, commit, frame_salt1, frame_salt2, f1, f2 = struct.unpack(">6I", header)
        if (frame_salt1, frame_salt2) != (salt1, salt2):
            break
        checksum = _checksum(page, *_checksum(header[:8], *checksum, order), order)
        if checksum != (f1, f2):
            break
        pending[number] = page
        if commit:
            committed |= pending
            pending = {}
            size = commit
        offset += 24 + page_size
    if not size:
        return database

    image = bytearray(database[: size * page_size])
    image.extend(bytes(size * page_size - len(image)))
    for number, page in committed.items():
        if number <= size:
            image[(number - 1) * page_size : number * page_size] = page
    return bytes(image)


def read_firefox_cookies(database: Path, *, now: float) -> list[Cookie]:
    """All cookies of the profile's normal tabs (not containers), read in memory only."""
    wal_path = database.with_name(database.name + "-wal")
    try:
        # The log first: if Firefox moves it into the database meanwhile, nothing is lost.
        wal = wal_path.read_bytes() if wal_path.is_file() else b""
        image = bytearray(apply_wal(database.read_bytes(), wal))
    except OSError as e:
        raise CookieError(
            t("Could not read the Firefox cookies. Close Firefox and try again.")
        ) from e
    if len(image) < 100:
        raise CookieError(t("Could not read the Firefox cookies. Close Firefox and try again."))
    image[18:20] = b"\x01\x01"  # mark it as an ordinary database: in-memory SQLite has no log

    connection = sqlite3.connect(":memory:")
    try:
        connection.deserialize(bytes(image))
        schema = connection.execute("PRAGMA user_version").fetchone()[0]
        rows = connection.execute(
            "SELECT host, name, value, path, expiry, isSecure FROM moz_cookies"
            " WHERE originAttributes = ''"
        ).fetchall()
    except sqlite3.Error as e:
        raise CookieError(
            t("Could not read the Firefox cookies. Close Firefox and try again.")
        ) from e
    finally:
        connection.close()

    cookies: list[Cookie] = []
    for host, name, value, path, expiry, secure in rows:
        expires = int(expiry or 0)
        if schema >= _MILLISECONDS_SINCE_SCHEMA:
            expires //= 1000
        if expires and expires < now:
            continue
        cookies.append(
            Cookie(str(host), str(name), str(value), str(path or "/"), expires, bool(secure))
        )
    return cookies


def youtube_only(cookies: Iterable[Cookie]) -> list[Cookie]:
    """Only YouTube's cookies: a Google account's other cookies stay in the browser."""
    return [
        cookie
        for cookie in cookies
        if (host := cookie.host.lstrip(".").lower()) == _DOMAIN or host.endswith("." + _DOMAIN)
    ]


def to_netscape(cookies: Sequence[Cookie]) -> str:
    """The cookies in the text format that yt-dlp reads."""
    lines = ["# Netscape HTTP Cookie File", ""]
    for cookie in cookies:
        subdomains = "TRUE" if cookie.host.startswith(".") else "FALSE"
        secure = "TRUE" if cookie.secure else "FALSE"
        fields = (cookie.host, subdomains, cookie.path, secure, str(cookie.expires), cookie.name)
        lines.append("\t".join((*fields, cookie.value)))
    return "\n".join(lines) + "\n"


# --- The encrypted file ------------------------------------------------------------------------


def take_from_firefox(
    target: Path,
    *,
    roots: Iterable[Path] | None = None,
    protect: Protect | None = None,
    now: datetime | None = None,
) -> SavedCookies:
    """Read YouTube's cookies from Firefox and save them encrypted to `target`."""
    if protect is None:
        if not dpapi.available():
            raise CookieError(t("Taking cookies works only on Windows."))
        protect = dpapi.protect
    moment = now or datetime.now(UTC)
    database = find_firefox_database(firefox_roots() if roots is None else roots)
    if database is None:
        raise CookieError(
            t(
                "Firefox was not found on this computer. Install Firefox and sign in to "
                "YouTube in it."
            )
        )
    cookies = youtube_only(read_firefox_cookies(database, now=moment.timestamp()))
    if not any(cookie.name in _SIGN_IN_COOKIES for cookie in cookies):
        raise CookieError(
            t(
                "No YouTube sign-in was found in Firefox. Sign in to YouTube in Firefox, then "
                "try again. If you are already signed in, close Firefox first."
            )
        )
    payload = {
        "browser": BROWSER,
        "taken": moment.astimezone(UTC).isoformat(),
        "count": len(cookies),
        "cookies": to_netscape(cookies),
    }
    try:
        encrypted = protect(json.dumps(payload).encode())
    except dpapi.DpapiError as e:
        raise CookieError(t("Windows could not encrypt the cookies.")) from e
    _write_atomically(target, _MAGIC + encrypted)
    return SavedCookies(BROWSER, moment.astimezone(UTC), len(cookies))


def _write_atomically(target: Path, data: bytes) -> None:
    temporary = target.with_name(target.name + ".tmp")
    try:
        temporary.write_bytes(data)  # already encrypted: nothing readable touches the disk
        temporary.replace(target)
    except OSError as e:
        temporary.unlink(missing_ok=True)
        raise CookieError(t("Could not save the cookies file: {error}", error=e)) from e


def _decrypt(path: Path, unprotect: Protect | None) -> dict[str, object]:
    if unprotect is None:
        if not dpapi.available():
            raise CookieError(t("The saved cookies can be read only on Windows."))
        unprotect = dpapi.unprotect
    try:
        data = path.read_bytes()
    except OSError as e:
        raise CookieError(t("Could not read the cookies file: {error}", error=e)) from e
    if not data.startswith(_MAGIC):
        raise CookieError(t("The saved cookies are damaged. Take them again."))
    try:
        payload = json.loads(unprotect(data[len(_MAGIC) :]))
    except dpapi.DpapiError as e:
        raise CookieError(
            t(
                "The saved cookies were taken on another computer or under another Windows "
                "account and cannot be decrypted here. Take them again on this computer."
            )
        ) from e
    except ValueError as e:
        raise CookieError(t("The saved cookies are damaged. Take them again.")) from e
    if not isinstance(payload, dict) or not isinstance(payload.get("cookies"), str):
        raise CookieError(t("The saved cookies are damaged. Take them again."))
    return payload


def load_text(path: Path, *, unprotect: Protect | None = None) -> str:
    """The decrypted cookies, in the text format yt-dlp reads. Keep them in memory only."""
    return str(_decrypt(path, unprotect)["cookies"])


def read_info(path: Path, *, unprotect: Protect | None = None) -> SavedCookies:
    """When and from where the saved cookies were taken. Decrypting also checks the file."""
    payload = _decrypt(path, unprotect)
    try:
        taken = datetime.fromisoformat(str(payload.get("taken")))
        count = int(str(payload.get("count")))
    except ValueError as e:
        raise CookieError(t("The saved cookies are damaged. Take them again.")) from e
    return SavedCookies(str(payload.get("browser") or BROWSER), taken, count)


def delete(path: Path) -> None:
    try:
        path.unlink(missing_ok=True)
    except OSError as e:
        raise CookieError(t("Could not delete the cookies file: {error}", error=e)) from e
