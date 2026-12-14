"""Discord music bot: plays music from YouTube and other sites in voice channels."""


def main() -> None:
    """Entry point of the `music-bot` command and of `python -m music_bot`."""
    # Imported here so that `import music_bot` stays instant.
    from .cli import main as cli_main

    cli_main()
