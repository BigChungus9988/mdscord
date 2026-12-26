"""Interface languages.

Texts are written in English in the code and wrapped in t(). The translations live in
locales.py, one entry per English text. English is the default and the fallback: a text with
no translation is shown in English.
"""

from .locales import MESSAGES

DEFAULT = "en"
# Language code -> what the language switch shows.
LANGUAGES: dict[str, str] = {"en": "EN", "uk": "UA", "ru": "RU"}

_current = DEFAULT


def normalize(code: str | None) -> str:
    """A supported language code; anything unknown becomes English."""
    code = (code or "").strip().lower().replace("_", "-").split("-")[0]
    if code == "ua":
        code = "uk"
    return code if code in LANGUAGES else DEFAULT


def set_language(code: str | None) -> str:
    global _current
    _current = normalize(code)
    return _current


def language() -> str:
    return _current


def translate(text: str, code: str) -> str:
    """The text in the given language, or the English text if there is no translation."""
    if code == DEFAULT:
        return text
    return MESSAGES.get(text, {}).get(code) or text


def t(text: str, /, **values: object) -> str:
    """The text in the current language, with {name} placeholders filled in."""
    translated = translate(text, _current)
    return translated.format(**values) if values else translated
