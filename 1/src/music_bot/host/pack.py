"""Packs the bot into a zip archive for moving it to another computer."""

import os
import time
import zipfile
from collections.abc import Iterable
from dataclasses import dataclass
from fnmatch import fnmatch
from pathlib import Path

from ..core.i18n import t
from .client_exe import MAGIC as PAYLOAD_MAGIC

# The folder that appears when the archive is unpacked.
ARCHIVE_ROOT = "music-bot"

# Things that are rebuilt on the new computer or belong to this one only.
_SKIP_DIRS = frozenset(
    {
        ".venv",
        ".tools",  # uv, downloaded by the launcher on first start
        ".git",
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
        ".mypy_cache",
        "node_modules",
        ".idea",
        ".vscode",
        ".claude",
        "dist",  # the client MusicBot.exe: it has the bot token inside
    }
)
# Cookies encrypted for this Windows account: never packed, they can't be decrypted elsewhere.
_SKIP_FILES = ("*.pyc", "*.pyo", "*.zip", "*.exe.tmp", "*.dpapi", "*.dpapi.tmp")
_SECRET_FILES = (".env", ".env.*", "cookies*.txt", "*.dpapi")
_NOT_SECRET = frozenset({".env.example"})


@dataclass(frozen=True)
class Archive:
    path: Path
    files: int
    size: int
    has_secrets: bool


def default_archive_name(*, with_secrets: bool) -> str:
    # The name itself reminds that such an archive must not be shared.
    suffix = "-with-token" if with_secrets else ""
    return f"music-bot{suffix}-{time.strftime('%Y-%m-%d')}.zip"


def is_secret(name: str) -> bool:
    return name not in _NOT_SECRET and any(fnmatch(name, pattern) for pattern in _SECRET_FILES)


def _has_payload(path: Path) -> bool:
    """A client exe (with the token sewn in), wherever it lies and whatever it is called."""
    if path.suffix.lower() != ".exe":
        return False
    try:
        with path.open("rb") as file:
            file.seek(0, os.SEEK_END)
            if file.tell() < len(PAYLOAD_MAGIC):
                return False
            file.seek(-len(PAYLOAD_MAGIC), os.SEEK_END)
            return file.read() == PAYLOAD_MAGIC
    except OSError:
        return False


def is_secret_file(path: Path, secret_paths: Iterable[Path] = ()) -> bool:
    """The token or what gives access to an account: .env, cookies, the client exe."""
    if is_secret(path.name) or _has_payload(path):
        return True
    resolved = path.resolve()
    return any(resolved == secret.resolve() for secret in secret_paths)


def collect_files(
    root: Path,
    *,
    include_secrets: bool,
    skip_dirs: Iterable[Path] = (),
    secret_paths: Iterable[Path] = (),
) -> list[Path]:
    """Every file worth moving to another computer, in a stable order.

    `secret_paths` are more files to treat like .env, such as the chosen cookies file.
    """
    skipped = {path.resolve() for path in skip_dirs}
    secrets = list(secret_paths)
    files: list[Path] = []
    for folder, dirs, names in os.walk(root):
        here = Path(folder)
        dirs[:] = sorted(
            name
            for name in dirs
            if name not in _SKIP_DIRS and (here / name).resolve() not in skipped
        )
        for name in sorted(names):
            if any(fnmatch(name, pattern) for pattern in _SKIP_FILES):
                continue
            if not include_secrets and is_secret_file(here / name, secrets):
                continue
            files.append(here / name)
    return files


def create_archive(
    root: Path,
    output: Path,
    *,
    include_secrets: bool,
    skip_dirs: Iterable[Path] = (),
    secret_paths: Iterable[Path] = (),
) -> Archive:
    secrets = list(secret_paths)
    files = collect_files(
        root, include_secrets=include_secrets, skip_dirs=skip_dirs, secret_paths=secrets
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    has_secrets = False
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            relative = path.relative_to(root).as_posix()
            info = zipfile.ZipInfo.from_file(path, f"{ARCHIVE_ROOT}/{relative}")
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, path.read_bytes())
            has_secrets = has_secrets or is_secret_file(path, secrets)
    return Archive(output, len(files), output.stat().st_size, has_secrets)


def format_size(size: int) -> str:
    if size < 1024 * 1024:
        return t("{value} KB", value=max(1, round(size / 1024)))
    return t("{value:.1f} MB", value=size / (1024 * 1024))
