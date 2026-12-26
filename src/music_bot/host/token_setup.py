"""Everything that deals with the bot token: checking, saving, the invite link."""

import base64
import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from ..core.envfile import update_env_file
from ..core.i18n import t

DEVELOPER_PORTAL = "https://discord.com/developers/applications"
_API_ME = "https://discord.com/api/v10/users/@me"
_USER_AGENT = "DiscordBot (music-bot setup, 0.1)"
_INVITE_SCOPES = ("bot", "applications.commands")

_TOKEN_RE = re.compile(r"[A-Za-z0-9_-]{18,}\.[A-Za-z0-9_-]{4,}\.[A-Za-z0-9_-]{20,}")
_ENV_LINE_RE = re.compile(r"\s*(?:export\s+)?DISCORD_TOKEN\s*=", re.IGNORECASE)


def clean_token(raw: str) -> str:
    """Strip what people paste along with a token: quotes, `DISCORD_TOKEN=`, the `Bot ` prefix."""
    token = raw.replace("﻿", "").strip().strip("\"'`").strip()
    if _ENV_LINE_RE.match(token):
        token = token.split("=", 1)[1].strip().strip("\"'`").strip()
    if token.lower().startswith("bot "):
        token = token[4:].strip()
    return token


def bot_id_from_token(token: str) -> int | None:
    """The first part of a bot token is the bot's ID in base64."""
    head = token.split(".", 1)[0]
    try:
        decoded = base64.urlsafe_b64decode(head + "=" * (-len(head) % 4)).decode("ascii")
    except ValueError:  # covers binascii.Error and UnicodeDecodeError
        return None
    if decoded.isdigit() and 15 <= len(decoded) <= 22:
        return int(decoded)
    return None


def token_problem(token: str) -> str | None:
    """Explain why the text cannot be a bot token; None if it looks like one."""
    if not token:
        return t("Paste the token into the field first.")
    if token.isdigit():
        return t(
            "This looks like an Application ID, not a token. The token is on the Bot "
            "page, button Reset Token."
        )
    if re.fullmatch(r"[0-9a-fA-F]{64}", token):
        return t(
            "This looks like a Public Key, not a token. The token is on the Bot "
            "page, button Reset Token."
        )
    if re.fullmatch(r"[A-Za-z0-9_-]{32}", token):
        return t(
            "This looks like a Client Secret from the OAuth2 page. You need the "
            "token from the Bot page: button Reset Token."
        )
    if not _TOKEN_RE.fullmatch(token) or bot_id_from_token(token) is None:
        return t(
            "This doesn't look like a bot token: it has three parts separated by "
            "dots. Copy it with the Copy button right after Reset Token."
        )
    return None


@dataclass(frozen=True)
class TokenCheck:
    status: Literal["ok", "invalid", "unreachable"]
    bot_name: str | None = None
    detail: str = ""


def check_token_online(token: str, timeout: float = 10.0) -> TokenCheck:
    """Ask Discord whether it accepts the token."""
    request = urllib.request.Request(
        _API_ME, headers={"Authorization": f"Bot {token}", "User-Agent": _USER_AGENT}
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.load(response)
    except urllib.error.HTTPError as e:
        if e.code == 401:
            return TokenCheck("invalid")
        return TokenCheck("unreachable", detail=t("Discord returned error {code}", code=e.code))
    except (OSError, ValueError) as e:  # no network, a timeout or a garbled answer
        return TokenCheck("unreachable", detail=str(getattr(e, "reason", e)))
    name = data.get("username") if isinstance(data, dict) else None
    return TokenCheck("ok", bot_name=str(name) if name else None)


def save_token(env_path: Path, token: str, *, example_path: Path | None = None) -> None:
    """Put the token into .env, keeping every other setting that is already there."""
    update_env_file(env_path, {"DISCORD_TOKEN": token}, example_path=example_path)


def invite_url(bot_id: int) -> str:
    """The link that adds the bot to a server with exactly the permissions it needs."""
    import discord  # a heavy import: keep the window quick to open

    # Reactions and the message history: the bot answers a link it was sent on a server with
    # a reaction (or a reply, with chat posts on), and Discord wants both rights for that.
    permissions = discord.Permissions(
        view_channel=True,
        send_messages=True,
        embed_links=True,
        add_reactions=True,
        read_message_history=True,
        connect=True,
        speak=True,
    )
    return discord.utils.oauth_url(bot_id, permissions=permissions, scopes=_INVITE_SCOPES)
