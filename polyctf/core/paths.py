"""XDG-compliant, repo-location-agnostic paths for PolyCTF state and cache."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path


def _is_windows() -> bool:
    return sys.platform == "win32" or os.name == "nt"


def _ensure_private_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    if not _is_windows():
        try:
            os.chmod(path, 0o700)
        except OSError:
            pass
    return path


def _migrate_legacy_posix_state(new_dir: Path) -> None:
    """Silently copy legacy ~/.local/share/polyctf state once if new_dir does not exist."""
    if _is_windows() or new_dir.exists():
        return
    xdg_data = os.environ.get("XDG_DATA_HOME", "").strip()
    data_root = Path(xdg_data).expanduser() if xdg_data else Path.home() / ".local" / "share"
    legacy_dir = data_root / "polyctf"
    if not legacy_dir.is_dir():
        return
    try:
        if legacy_dir.resolve() == new_dir.resolve():
            return
    except OSError:
        return
    try:
        shutil.copytree(legacy_dir, new_dir, dirs_exist_ok=True, symlinks=True)
        os.chmod(new_dir, 0o700)
    except OSError:
        pass


def get_state_dir() -> Path:
    """Return the mutable user-state directory for PolyCTF.

    Precedence:
      1. ``POLYCTF_STATE_DIR`` env override
      2. Legacy ``POLYCTF_HOME`` env override (backward compatibility)
      3. Windows: ``%APPDATA%\\PolyCTF``
      4. POSIX: ``${XDG_STATE_HOME:-~/.local/state}/polyctf``
    """
    override = os.environ.get("POLYCTF_STATE_DIR", "").strip()
    if not override:
        override = os.environ.get("POLYCTF_HOME", "").strip()
    if override:
        return _ensure_private_dir(Path(override).expanduser())

    if _is_windows():
        appdata = os.environ.get("APPDATA", "").strip()
        root = Path(appdata).expanduser() if appdata else Path.home() / "AppData" / "Roaming"
        base = root / "PolyCTF"
    else:
        xdg_state = os.environ.get("XDG_STATE_HOME", "").strip()
        root = Path(xdg_state).expanduser() if xdg_state else Path.home() / ".local" / "state"
        base = root / "polyctf"
        _migrate_legacy_posix_state(base)
    return _ensure_private_dir(base)


def get_cache_dir() -> Path:
    """Return the heavy cache directory (images/ISOs/rootfs) for PolyCTF.

    Precedence:
      1. ``POLYCTF_CACHE_DIR`` env override
      2. Windows: ``%LOCALAPPDATA%\\PolyCTF\\cache``
      3. POSIX: ``${XDG_CACHE_HOME:-~/.cache}/polyctf``
    """
    override = os.environ.get("POLYCTF_CACHE_DIR", "").strip()
    if override:
        return _ensure_private_dir(Path(override).expanduser())

    if _is_windows():
        local_appdata = os.environ.get("LOCALAPPDATA", "").strip()
        root = Path(local_appdata).expanduser() if local_appdata else Path.home() / "AppData" / "Local"
        base = root / "PolyCTF" / "cache"
    else:
        xdg_cache = os.environ.get("XDG_CACHE_HOME", "").strip()
        root = Path(xdg_cache).expanduser() if xdg_cache else Path.home() / ".cache"
        base = root / "polyctf"
    return _ensure_private_dir(base)


def get_logs_dir(state_dir: Path | None = None) -> Path:
    """Return the user logs directory inside state_dir."""
    return _ensure_private_dir((state_dir or get_state_dir()) / "logs")


def get_reports_dir(state_dir: Path | None = None) -> Path:
    """Return the exported reports directory inside state_dir."""
    return _ensure_private_dir((state_dir or get_state_dir()) / "reports")


def get_repo_root() -> Path:
    """Return the PolyCTF repository root directory (read-only engine location)."""
    return Path(__file__).resolve().parents[2]
