"""Self-check: tries out on this computer everything the bot needs to play music."""

import asyncio
import platform
import shutil
import subprocess
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Literal

from ..core.config import Settings
from ..core.i18n import t
from .supervisor import NO_WINDOW
from .token_setup import check_token_online, token_problem

Status = Literal["ok", "warn", "fail"]
_LABELS: dict[Status, str] = {"ok": "OK", "warn": "WARNING", "fail": "ERROR"}
_TEST_QUERY = "Rick Astley Never Gonna Give You Up"
# One second of sound is 50 Opus packets.
_PACKETS_WANTED = 50


@dataclass(frozen=True)
class CheckResult:
    name: str
    status: Status
    detail: str


def _first_line(command: list[str]) -> str:
    result = subprocess.run(
        command,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
        check=True,
        creationflags=NO_WINDOW,
    )
    lines = (result.stdout or result.stderr).splitlines()
    return lines[0].strip() if lines else ""


def check_python() -> CheckResult:
    detail = f"{platform.python_version()}, {platform.system()} {platform.release()}"
    return CheckResult("Python", "ok", f"{detail}, {platform.machine()}")


def check_token(settings: Settings) -> CheckResult:
    name = t("Discord token")
    if settings.discord_token is None:
        return CheckResult(name, "fail", t("not entered. Enter it on the Settings page."))
    token = settings.discord_token.get_secret_value()
    if problem := token_problem(token):
        return CheckResult(name, "fail", problem)
    check = check_token_online(token)
    if check.status == "ok":
        return CheckResult(name, "ok", t("valid, bot “{bot_name}”", bot_name=check.bot_name))
    if check.status == "invalid":
        return CheckResult(
            name, "fail", t("Discord rejected it. Get a new token and enter it again.")
        )
    return CheckResult(name, "warn", t("could not check: {detail}", detail=check.detail))


def check_voice() -> CheckResult:
    name = t("Voice")
    from discord import voice_client, voice_state

    missing = [
        package
        for package, present in (
            ("PyNaCl", getattr(voice_client, "has_nacl", False)),
            ("davey", getattr(voice_state, "has_dave", False)),
        )
        if not present
    ]
    if missing:
        return CheckResult(
            name, "fail", t("libraries not installed: {value}", value=", ".join(missing))
        )
    from ..music.voice import dave_problem

    if problem := dave_problem():
        return CheckResult(name, "fail", problem)
    return CheckResult(name, "ok", t("voice encryption (DAVE) is supported"))


def _ffmpeg_path(settings: Settings) -> str:
    import imageio_ffmpeg

    return settings.ffmpeg_path or imageio_ffmpeg.get_ffmpeg_exe()


def check_ffmpeg(settings: Settings) -> CheckResult:
    name = "FFmpeg"
    try:
        version = _first_line([_ffmpeg_path(settings), "-version"])
    except (OSError, RuntimeError, subprocess.SubprocessError) as e:
        return CheckResult(name, "fail", t("does not start: {e}", e=e))
    return CheckResult(name, "ok", " ".join(version.split()[:3]))


def check_deno() -> CheckResult:
    name = t("Deno (needed for YouTube)")
    exe = shutil.which("deno")
    if exe is None:
        return CheckResult(name, "warn", t("not found: some YouTube videos may not play"))
    try:
        version = _first_line([exe, "--version"])
    except (OSError, subprocess.SubprocessError) as e:
        return CheckResult(name, "warn", t("does not start: {e}", e=e))
    return CheckResult(name, "ok", " ".join(version.split()[:2]))


async def _play_test_track(settings: Settings) -> str:
    """Search YouTube, resolve a stream and read a second of sound through FFmpeg."""
    from ..music.errors import TrackError
    from ..music.player import RETRY_SAME_URL_DELAY, build_audio_source
    from ..music.sources import TrackResolver
    from ..music.tracks import StreamInfo

    async def reads_sound(stream: StreamInfo) -> bool:
        source = build_audio_source(stream, _ffmpeg_path(settings))
        packets = 0
        try:
            async with asyncio.timeout(60):
                for _ in range(_PACKETS_WANTED):
                    if not await asyncio.to_thread(source.read):
                        break
                    packets += 1
        except TimeoutError:
            pass
        finally:
            source.cleanup()
        return packets >= _PACKETS_WANTED // 2

    resolver = TrackResolver(settings)
    track = (await resolver.search(_TEST_QUERY, requester_id=0))[0]
    # The same three attempts the player makes: the URL, the URL a bit later, a fresh URL.
    for attempt in (1, 2, 3):
        if attempt == 2:
            await asyncio.sleep(RETRY_SAME_URL_DELAY)
        elif attempt == 3:
            track.stream = None
        stream = await resolver.resolve_stream(track)
        if (delay := stream.seconds_until_available()) > 0:
            await asyncio.sleep(min(delay + 0.5, 30))
        if await reads_sound(stream):
            return track.title
    raise TrackError(t("the track was found, but FFmpeg could not read the audio"))


def check_youtube(settings: Settings) -> CheckResult:
    name = t("YouTube: search and audio")
    from ..music.errors import TrackError

    try:
        title = asyncio.run(_play_test_track(settings))
    except TrackError as e:
        return CheckResult(name, "fail", str(e))
    except Exception as e:
        return CheckResult(name, "fail", f"{type(e).__name__}: {e}")
    return CheckResult(name, "ok", t("found and read the track “{title}”", title=title))


def iter_results(settings: Settings) -> Iterator[CheckResult]:
    """Run the checks one by one, yielding each result as soon as it is known."""
    checks: tuple[Callable[[], CheckResult], ...] = (
        check_python,
        lambda: check_token(settings),
        check_voice,
        lambda: check_ffmpeg(settings),
        check_deno,
        lambda: check_youtube(settings),
    )
    for check in checks:
        try:
            yield check()
        except Exception as e:  # a check must never take the whole report down
            yield CheckResult(t("Check"), "fail", f"{type(e).__name__}: {e}")


def summarize(results: list[CheckResult]) -> str:
    failed = sum(result.status == "fail" for result in results)
    if failed:
        return t("Problems found: {failed}. Fix them and run the check again.", failed=failed)
    if any(result.status == "warn" for result in results):
        return t("No serious problems, but look at the warnings.")
    return t("All good: the bot is ready.")


def run_doctor(settings: Settings) -> bool:
    """Console version: run every check and print the results; True if nothing is broken."""
    print(t("Checking everything the bot needs. This takes about half a minute.\n"), flush=True)
    results: list[CheckResult] = []
    for result in iter_results(settings):
        results.append(result)
        print(f"  {t(_LABELS[result.status]):<9} {result.name}: {result.detail}", flush=True)
    print(f"\n{summarize(results)}", flush=True)
    return not any(result.status == "fail" for result in results)
