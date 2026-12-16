"""Changing settings in the .env file without losing what is already there."""

import re
from collections.abc import Mapping
from pathlib import Path

_HEADER = "# Music bot settings. Don't show the token to anyone: it gives control over the bot."
# Values made only of these characters need no quotes.
_PLAIN_VALUE_RE = re.compile(r"[A-Za-z0-9_.:/\\@%+=,~-]*")


def format_value(value: str) -> str:
    """Write a value so that the .env parser reads back exactly the same text."""
    if _PLAIN_VALUE_RE.fullmatch(value):
        return value
    if "'" not in value:
        return f"'{value}'"  # single quotes are literal: backslashes in paths stay as they are
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def _find(lines: list[str], pattern: str) -> int | None:
    regex = re.compile(pattern, re.IGNORECASE)
    return next((index for index, text in enumerate(lines) if regex.match(text)), None)


def _find_all(lines: list[str], pattern: str) -> list[int]:
    regex = re.compile(pattern, re.IGNORECASE)
    return [index for index, text in enumerate(lines) if regex.match(text)]


def update_env_file(
    path: Path, changes: Mapping[str, str | None], *, example_path: Path | None = None
) -> None:
    """Set the given keys (None removes a key) and keep every other line as it is.

    A new file is started from the example, so the optional settings stay visible as comments.
    """
    if path.exists():
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    elif example_path is not None and example_path.exists():
        lines = example_path.read_text(encoding="utf-8").splitlines()
        # The example opens with instructions for filling it in by hand: not needed here.
        start = next(
            (i for i, text in enumerate(lines) if text.strip() and not text.startswith("#")),
            len(lines),
        )
        lines = [_HEADER, *lines[start:]]
    else:
        lines = [_HEADER]

    for key, value in changes.items():
        name = re.escape(key)
        # A key written twice (by hand, or pasted in again): the last line is the one that is
        # read, so that is the one to change, and the earlier ones go.
        active = _find_all(lines, rf"\s*(?:export\s+)?{name}\s*=")
        line = f"{key}={format_value(value)}" if value is not None else None
        if active:
            if line is not None:
                lines[active[-1]] = line
                active = active[:-1]
            for index in reversed(active):
                del lines[index]
            continue
        if line is None:
            continue
        # Put the value where the example describes this setting.
        commented = _find(lines, rf"\s*#\s*{name}\s*=")
        if commented is not None:
            lines[commented] = line
        else:
            lines.append(line)

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
