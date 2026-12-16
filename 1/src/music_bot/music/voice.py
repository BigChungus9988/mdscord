"""Checks on the voice encryption (DAVE) that Discord requires in voice channels.

Since March 2026 Discord accepts only end-to-end encrypted sound (the DAVE protocol) in
ordinary voice channels. discord.py does this with the davey library. If the two do not fit
together, the bot joins and shows as speaking, but its packets go out without the DAVE layer
and the listeners' apps throw them away: nobody hears anything.
"""

import inspect
import logging
from importlib import metadata

import discord

from ..core.i18n import t

log = logging.getLogger(__name__)


def library_version(name: str) -> str:
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return "not installed"


def dave_problem() -> str | None:
    """Why the installed discord.py and davey can't encrypt the bot's sound, or None."""
    from discord import gateway, voice_state

    if not getattr(voice_state, "has_dave", False):
        return t("libraries not installed: {value}", value="davey")
    import davey

    # davey 0.2 sets the encryption key only in prepare_transition / execute_transition.
    # A discord.py that never calls them sends every packet unencrypted.
    if hasattr(davey.DaveSession, "prepare_transition"):
        try:
            source = inspect.getsource(gateway)
        except OSError, TypeError:
            return None  # can't look inside: assume it fits
        if "prepare_transition" not in source:
            return t(
                "davey {davey} does not work with discord.py {discord}: the bot would show as "
                "speaking, but nobody would hear it. Update the bot so it installs davey 0.1.",
                davey=library_version("davey"),
                discord=discord.__version__,
            )
    return None


def describe(voice: discord.VoiceClient) -> str:
    """One line for the log: how the bot's sound is encrypted right now."""
    connection = getattr(voice, "_connection", None)
    mode = getattr(voice, "mode", None) or "?"
    version = getattr(connection, "dave_protocol_version", 0)
    if not version:
        return f"voice: mode {mode}, DAVE off"
    ready = bool(getattr(connection, "can_encrypt", False))
    return f"voice: mode {mode}, DAVE v{version}, encryption {'ready' if ready else 'NOT ready'}"


def dave_ready(voice: discord.VoiceClient) -> bool:
    """The bot's packets will be end-to-end encrypted (or the channel doesn't use DAVE)."""
    connection = getattr(voice, "_connection", None)
    if not getattr(connection, "dave_protocol_version", 0):
        return True
    return bool(getattr(connection, "can_encrypt", False))
