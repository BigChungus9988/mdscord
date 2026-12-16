"""Errors whose text is shown to Discord users as is."""

from discord import app_commands


class MusicError(app_commands.AppCommandError):
    """A user-facing error: the command tree sends its message to the chat."""


class TrackError(MusicError):
    """A track could not be found or played."""
