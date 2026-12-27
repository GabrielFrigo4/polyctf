"""PolyCTF: offline multi-OS CTF orchestrator in pure Python 3 stdlib."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version as _pkg_version
from pathlib import Path

__all__ = ["__version__", "read_version"]


def read_version() -> str:
    """Return the canonical PolyCTF version from the root VERSION file."""
    version_file = Path(__file__).resolve().parent.parent / "VERSION"
    if version_file.is_file():
        text = version_file.read_text(encoding="utf-8").strip()
        if text:
            return text
    try:
        return _pkg_version("polyctf")
    except PackageNotFoundError:
        return "0.0.0-dev"


__version__ = read_version()
