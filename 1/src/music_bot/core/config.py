"""Bot settings, read from environment variables and the .env file."""

from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class ConfigError(Exception):
    """The .env file has invalid values; the message lists them one per line."""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8-sig",  # tolerate the BOM that old Notepad versions add
        env_ignore_empty=True,
        extra="ignore",
    )

    # Empty until the setup wizard (or the user) puts the token into .env.
    discord_token: SecretStr | None = None
    # Leave the voice channel when the queue stays empty for idle_timeout seconds.
    leave_when_idle: bool = True
    idle_timeout: int = Field(default=300, ge=10)
    # Leave the voice channel when nobody is left in it for alone_timeout seconds.
    leave_when_alone: bool = True
    alone_timeout: int = Field(default=60, ge=5)
    max_queue_size: int = Field(default=500, ge=1)
    max_playlist_size: int = Field(default=100, ge=1)
    # Custom ffmpeg executable; by default the one bundled with imageio-ffmpeg is used.
    ffmpeg_path: str | None = None
    # YouTube cookies in Netscape format, for when YouTube starts asking to sign in.
    cookies_file: Path | None = None
    # How often the bot restarts itself (only while idle) to pick up a fresh yt-dlp; 0 = never.
    update_interval_hours: int = Field(default=24, ge=0)
    # Start the bot as soon as the control window opens.
    start_on_open: bool = False
    # Media keys (play/pause, next, previous) control the music while it plays through here.
    media_keys: bool = True
    # Post in Discord text chats: the "now playing" card, "added to the queue", "leaving" and
    # the like. Off: the bot writes nothing there, and the answers to slash commands are seen
    # only by the person who typed the command (Discord needs some answer to every command).
    chat_messages: bool = False
    # A link sent to the bot in a direct message, or posted on a server with the bot mentioned,
    # goes into the queue (by anyone; the window shows who added it). Discord gives a bot the
    # text of these two kinds of messages without the Message Content intent.
    message_links: bool = True
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    log_dir: Path = Path("logs")

    # Interface and bot language: en, uk or ru (anything else means en).
    language: str = "en"
    # The look of the window: dark, light or system (as in Windows); an accent color by name.
    theme: str = "dark"
    accent: str = "violet"
    # A whole look instead (standard, stage, discord, air, bento, hifi, synthwave).
    skin: str = "standard"
    # How the playback part of the window is laid out: player (a big cover, a round play button
    # and the queue with covers, like a music app) or classic (the compact card).
    layout: str = "player"
    # Whether a skin's picture moves (the Synthwave sunset: the floor, the stars, the sun).
    # It is drawn 25 times a second while the window shows it; false keeps it still.
    animation: bool = True
    # The experimental version (the box at the bottom of the window): absurd but fun controls,
    # such as a roulette and a snake for the volume, and a Next button that runs away.
    experimental: bool = False
    # The odd way marked with a star in the experimental lab: the main one, the lab opens on it.
    experiment_favorite: str = ""
    # The name the others see while this computer hosts the bot ("Hosted by: Anna"). Only what the
    # person typed in the program: nothing is taken from the computer or the Discord account.
    host_name: str | None = None
    # A text channel for the service message that tells who hosts the bot. By default the bot
    # keeps it in its direct messages with the owner of the bot application.
    hosting_channel_id: int | None = None
    # The simple window with one button: set by the client MusicBot.exe (see client_exe.py).
    simple_mode: bool = False
    # Where the client MusicBot.exe downloads the code from: "owner/repo" on GitHub.
    github_repo: str | None = None
    github_branch: str = "main"
    # A track for the gift button: when the window is in Ukrainian, a gift box shows in it
    # and pressing it adds this link or song name to the queue. Set on the Client exe page.
    gift_track: str | None = None
    # False: the gift stays saved but is left out of the client file and of this window.
    gift_enabled: bool = True

    @property
    def display_host_name(self) -> str:
        """The name the person typed in the program; empty until they do."""
        return (self.host_name or "").strip()


def load_settings() -> Settings:
    try:
        return Settings()
    except ValidationError as e:
        problems = [
            f"{'.'.join(str(part) for part in error['loc']).upper() or '?'}: {error['msg']}"
            for error in e.errors()
        ]
        raise ConfigError("\n".join(problems)) from e
