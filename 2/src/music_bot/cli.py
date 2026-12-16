"""The `music-bot` command. Without arguments it opens the control window."""

import argparse
import io
import os
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from .core.config import ConfigError, Settings, load_settings
from .core.i18n import t
from .core.paths import project_root
from .host.control import EXIT_CONFIG_ERROR, EXIT_OK


def _prepare_process() -> Path:
    # A console or a pipe in a legacy code page must not crash on Cyrillic or emoji.
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(errors="backslashreplace")
    # .env and logs/ are looked up in the project folder wherever the command is run from.
    root = project_root()
    os.chdir(root)
    # yt-dlp looks for deno in PATH, and deno is installed next to the Python executable.
    scripts = str(Path(sys.executable).parent)
    os.environ["PATH"] = scripts + os.pathsep + os.environ.get("PATH", "")
    return root


def _load_or_report() -> Settings | None:
    try:
        return load_settings()
    except ConfigError as e:
        print(t("Error in the settings (.env file):"), file=sys.stderr)
        for line in str(e).splitlines():
            print(f"  {line}", file=sys.stderr)
        return None


def _cmd_gui(args: argparse.Namespace, root: Path) -> int:
    from .core.version import find_launcher

    # First, before the slow imports: MusicBot.exe exits a few seconds after it starts us.
    launcher = find_launcher()
    from .gui import run_gui

    return run_gui(root, launcher=launcher)


def _cmd_bot(args: argparse.Namespace, root: Path) -> int:
    settings = _load_or_report()
    if settings is None:
        return EXIT_CONFIG_ERROR
    from .host.app import run_bot

    return run_bot(settings)


def _cmd_doctor(args: argparse.Namespace, root: Path) -> int:
    settings = _load_or_report()
    if settings is None:
        return EXIT_CONFIG_ERROR
    from .host.doctor import run_doctor

    return EXIT_OK if run_doctor(settings) else 1


def _cmd_pack(args: argparse.Namespace, root: Path) -> int:
    from .host.pack import create_archive, default_archive_name, format_size

    settings = _load_or_report()
    log_dir = settings.log_dir if settings else Path("logs")
    output = args.output or root / default_archive_name(with_secrets=args.with_token)
    cookies = [root / settings.cookies_file] if settings and settings.cookies_file else []
    archive = create_archive(
        root,
        output.resolve(),
        include_secrets=args.with_token,
        skip_dirs=[log_dir],
        secret_paths=cookies,
    )
    print(t("Done: {path}", path=archive.path))
    print(t("Files: {files}, size: {size}.", files=archive.files, size=format_size(archive.size)))
    if archive.has_secrets:
        print(t("The archive contains the token: don't show it to anyone."))
    return EXIT_OK


def _cmd_build_exe(args: argparse.Namespace, root: Path) -> int:
    from .host import client_exe

    settings = _load_or_report()
    if settings is None:
        return EXIT_CONFIG_ERROR
    if settings.discord_token is None:
        print(
            t("Enter the bot token in the Music Bot window first (Settings page)."), file=sys.stderr
        )
        return EXIT_CONFIG_ERROR
    repo = client_exe.normalize_repo(args.repo or settings.github_repo or "")
    branch = args.branch or settings.github_branch
    if problem := client_exe.repo_problem(repo) or client_exe.branch_problem(branch):
        print(problem, file=sys.stderr)
        print(t("Example: music-bot build-exe --repo user/music-bot"), file=sys.stderr)
        return EXIT_CONFIG_ERROR
    if warning := client_exe.check_repo_online(repo, branch):
        print(t("Warning: {warning}", warning=warning), file=sys.stderr)
    payload = client_exe.Payload(
        token=settings.discord_token.get_secret_value(),
        repo=repo,
        branch=branch,
        hosting_channel_id=settings.hosting_channel_id,
        gift_track=(settings.gift_track or "").strip() if settings.gift_enabled else "",
    )
    output = args.output or root / client_exe.DEFAULT_OUTPUT
    try:
        built = client_exe.build(root / "MusicBot.exe", output.resolve(), payload)
    except (OSError, ValueError) as error:
        print(t("Failed: {error}", error=error), file=sys.stderr)
        return 1
    print(t("Done: {built}", built=built))
    print(
        t(
            "This file contains the bot token: give it only to people you trust and "
            "don't post it online."
        )
    )
    return EXIT_OK


_COMMANDS: dict[str, Callable[[argparse.Namespace, Path], int]] = {
    "gui": _cmd_gui,
    "bot": _cmd_bot,
    "doctor": _cmd_doctor,
    "pack": _cmd_pack,
    "build-exe": _cmd_build_exe,
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="music-bot",
        description=t("Music bot for Discord. Without a command, the control window opens."),
    )
    commands = parser.add_subparsers(dest="command", title=t("commands"), metavar=t("command"))
    commands.add_parser("gui", help=t("control window (default)"))
    commands.add_parser("bot", help=t("run only the bot itself, in this console"))
    commands.add_parser("doctor", help=t("check that everything works on this computer"))
    pack = commands.add_parser(
        "pack", help=t("pack the bot into a zip to move it to another computer")
    )
    pack.add_argument(
        "--with-token", action="store_true", help=t("put the .env file into the archive")
    )
    pack.add_argument("--output", type=Path, help=t("where to save the archive"))
    build = commands.add_parser(
        "build-exe",
        help=t("build the client MusicBot.exe: token inside, code downloaded from GitHub"),
    )
    build.add_argument("--repo", help=t("public GitHub repository: owner/name"))
    build.add_argument("--branch", help=t("branch (default: main)"))
    build.add_argument("--output", type=Path, help=t("where to save (default: dist\\MusicBot.exe)"))
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    root = _prepare_process()
    args = build_parser().parse_args(argv)
    try:
        code = _COMMANDS[args.command or "gui"](args, root)
    except KeyboardInterrupt:
        code = 130
    sys.exit(code)
