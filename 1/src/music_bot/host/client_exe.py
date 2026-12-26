"""Client MusicBot.exe: the launcher with the token and the GitHub repository sewn in.

The launcher (launcher/Launcher.cs) looks at the end of its own file. When it finds a payload
there, it works as an installer: it downloads the code from GitHub into the user's
AppData\\Local\\MusicBot, writes the token into .env and opens the simple window. The code
itself never contains the token, so the repository can be public.

The end of the file looks like this:

    <the launcher> <payload> <payload length: 4 bytes, little endian> <MAGIC: 8 bytes>

The payload is "KEY=value" lines in UTF-8, XOR-ed with a fixed key and base64-encoded. That
is not protection (anyone with the file can get the token out), only a way to keep the token
from being found by tools that scan files for leaked secrets and get it reset.
Readers skip keys they don't know, so a new key can be added later without breaking older exes.
"""

import base64
import json
import re
import urllib.error
import urllib.request
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from ..core.i18n import t

MAGIC = b"MBPAYLD1"
# Must match the key in Launcher.cs.
_XOR_KEY = b"MusicBot-launcher"
_TRAILER = 4 + len(MAGIC)
_MAX_PAYLOAD = 64 * 1024

DEFAULT_OUTPUT = Path("dist") / "MusicBot.exe"
_REPO_RE = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9._-]{1,100}")
_URL_RE = re.compile(r"(?:https?://)?(?:www\.)?github\.com/([^/\s]+/[^/\s#?]+?)(?:\.git)?/?")
_BRANCH_RE = re.compile(r"[A-Za-z0-9._/-]{1,100}")
_USER_AGENT = "MusicBot-builder"


@dataclass(frozen=True)
class Payload:
    token: str
    repo: str
    branch: str = "main"
    hosting_channel_id: int | None = None
    gift_track: str = ""

    def to_lines(self) -> dict[str, str]:
        lines = {
            "DISCORD_TOKEN": self.token,
            "GITHUB_REPO": self.repo,
            "GITHUB_BRANCH": self.branch,
        }
        if self.hosting_channel_id is not None:
            lines["HOSTING_CHANNEL_ID"] = str(self.hosting_channel_id)
        if self.gift_track:
            lines["GIFT_TRACK"] = self.gift_track
        return lines


def normalize_repo(text: str) -> str:
    """ "owner/repo" from what people paste: the address of the page, with or without .git."""
    value = text.strip()
    if match := _URL_RE.fullmatch(value):
        value = match[1]
    return value.removesuffix(".git").strip("/")


def repo_problem(repo: str) -> str | None:
    if not repo:
        return t("Enter the GitHub repository as owner/name, for example user/music-bot.")
    if not _REPO_RE.fullmatch(repo):
        return t("A repository is written as owner/name, for example user/music-bot.")
    return None


def branch_problem(branch: str) -> str | None:
    if not _BRANCH_RE.fullmatch(branch) or ".." in branch:
        return t("A branch name may contain only Latin letters, digits and . _ / -")
    return None


GIFT_MAX = 300
# How the launcher's code holds the key (.NET keeps its strings in UTF-16): a launcher built
# before the gift doesn't have it and would skip the gift without a word.
_GIFT_KEY = "GIFT_TRACK".encode("utf-16-le")


def gift_problem(gift: str) -> str | None:
    """What is wrong with the gift track (a link or a song name; empty means no gift)."""
    if "\n" in gift or "\r" in gift or len(gift) > GIFT_MAX:
        return t("The gift track is one line: a link or a song name, up to 300 characters.")
    return None


def _scramble(data: bytes) -> bytes:
    return bytes(byte ^ _XOR_KEY[index % len(_XOR_KEY)] for index, byte in enumerate(data))


def encode(values: Mapping[str, str]) -> bytes:
    text = "".join(f"{key}={value}\n" for key, value in values.items())
    return base64.b64encode(_scramble(text.encode("utf-8")))


def decode(blob: bytes) -> dict[str, str]:
    text = _scramble(base64.b64decode(blob, validate=True)).decode("utf-8")
    values: dict[str, str] = {}
    for line in text.splitlines():
        key, sep, value = line.partition("=")
        if sep:
            values[key.strip()] = value.strip()
    return values


def split(data: bytes) -> tuple[bytes, bytes | None]:
    """The launcher itself and its payload (None if it has none)."""
    if len(data) < _TRAILER or data[-len(MAGIC) :] != MAGIC:
        return data, None
    length = int.from_bytes(data[-_TRAILER : -len(MAGIC)], "little")
    start = len(data) - _TRAILER - length
    if length <= 0 or length > _MAX_PAYLOAD or start < 0:
        return data, None
    return data[:start], data[start : len(data) - _TRAILER]


def read_payload(exe: Path) -> dict[str, str] | None:
    _, blob = split(exe.read_bytes())
    if blob is None:
        return None
    try:
        return decode(blob)
    except ValueError:
        return None


def build(base: Path, output: Path, payload: Payload) -> Path:
    """Write the client exe: the base launcher with the payload at its end."""
    if not base.is_file():
        raise FileNotFoundError(
            t(
                "{base} is missing. Build the launcher first: powershell "
                "-ExecutionPolicy Bypass -File launcher\\build.ps1",
                base=base,
            )
        )
    if problem := (
        repo_problem(payload.repo)
        or branch_problem(payload.branch)
        or gift_problem(payload.gift_track)
    ):
        raise ValueError(problem)
    launcher, _ = split(base.read_bytes())  # never stack a second payload on an old one
    if payload.gift_track and _GIFT_KEY not in launcher:
        raise ValueError(
            t(
                "{base} was built before the gift and would leave it out. Build the launcher "
                "again: powershell -ExecutionPolicy Bypass -File launcher\\build.ps1. Or turn "
                "the gift off.",
                base=base.name,
            )
        )
    blob = encode(payload.to_lines())
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_name(output.name + ".tmp")
    temporary.write_bytes(launcher + blob + len(blob).to_bytes(4, "little") + MAGIC)
    temporary.replace(output)
    return output


def check_repo_online(repo: str, branch: str, timeout: float = 10.0) -> str | None:
    """None if the client exe can download the code; otherwise what is wrong, for people."""
    request = urllib.request.Request(
        f"https://api.github.com/repos/{repo}",
        headers={"User-Agent": _USER_AGENT, "Accept": "application/vnd.github+json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            info = json.load(response)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return t(
                "Repository {repo} was not found. It must be public, or the client exe "
                "can't download the code.",
                repo=repo,
            )
        return t("GitHub returned error {code}.", code=error.code)
    except (OSError, ValueError) as error:
        return t("Could not reach GitHub ({error}).", error=getattr(error, "reason", error))
    if isinstance(info, dict) and info.get("private"):
        return t("Repository {repo} is private. Make it public.", repo=repo)
    raw = urllib.request.Request(
        f"https://raw.githubusercontent.com/{repo}/{branch}/pyproject.toml",
        headers={"User-Agent": _USER_AGENT},
    )
    try:
        with urllib.request.urlopen(raw, timeout=timeout):
            pass
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return t(
                "Branch {branch} has no pyproject.toml in the repository root. Upload "
                "the whole project folder there (or check the branch name).",
                branch=branch,
            )
        return t("GitHub returned error {code}.", code=error.code)
    except OSError as error:
        return t("Could not reach GitHub ({error}).", error=getattr(error, "reason", error))
    return None
