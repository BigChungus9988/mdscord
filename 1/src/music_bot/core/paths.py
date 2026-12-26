"""Where the project lives on disk."""

from pathlib import Path


def project_root() -> Path:
    """The folder with pyproject.toml, .env and logs (the working directory if not found)."""
    candidate = Path(__file__).resolve().parents[3]
    if (candidate / "pyproject.toml").is_file():
        return candidate
    return Path.cwd()
