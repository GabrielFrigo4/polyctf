"""Lifecycle cleanup (clean / distclean) and safe git self-update helpers."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any

from polyctf.core.paths import get_cache_dir, get_repo_root, get_state_dir


def _is_safe_to_delete(path: Path) -> bool:
    """Refuse to delete root or home directories."""
    try:
        resolved = path.resolve()
        home = Path.home().resolve()
    except OSError:
        return False
    if resolved == home or len(resolved.parts) < 2:
        return False
    return True


def _dir_size_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    if path.is_file() or path.is_symlink():
        try:
            return path.lstat().st_size
        except OSError:
            return 0
    total = 0
    for child in path.rglob("*"):
        if child.is_file() and not child.is_symlink():
            try:
                total += child.stat().st_size
            except OSError:
                pass
    return total


def _remove_path(path: Path) -> int:
    """Remove a file or directory tree safely, returning bytes freed."""
    if not path.exists() and not path.is_symlink():
        return 0
    if not _is_safe_to_delete(path):
        return 0
    freed = _dir_size_bytes(path)
    try:
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        else:
            path.unlink()
    except OSError:
        return 0
    return freed


def clean_runtime(
    state_dir: Path | None = None,
    cache_dir: Path | None = None,
    runtime_log: Path | None = None,
) -> dict[str, Any]:
    """Remove logs, temporary artifacts, and caches while preserving user progress and imported tracks."""
    s_dir = (state_dir or get_state_dir()).resolve()
    c_dir = (cache_dir or get_cache_dir()).resolve()
    targets: list[Path] = [
        s_dir / "logs",
        s_dir / "tmp",
        s_dir / "cache",
        c_dir,
    ]
    if runtime_log is not None:
        targets.append(runtime_log)

    removed: list[str] = []
    bytes_freed = 0
    seen: set[Path] = set()
    for target in targets:
        try:
            resolved = target.resolve()
        except OSError:
            resolved = target
        if resolved in seen or not target.exists():
            continue
        seen.add(resolved)
        freed = _remove_path(target)
        if not target.exists():
            removed.append(str(target))
            bytes_freed += freed

    return {
        "ok": True,
        "action": "clean",
        "state_dir": str(s_dir),
        "cache_dir": str(c_dir),
        "removed_paths": removed,
        "bytes_freed": bytes_freed,
        "preserved": ["state.db", "secret.key", "tracks", "reports"],
    }


def distclean_runtime(
    state_dir: Path | None = None,
    cache_dir: Path | None = None,
) -> dict[str, Any]:
    """Completely wipe PolyCTF user state and caches."""
    s_dir = (state_dir or get_state_dir()).resolve()
    c_dir = (cache_dir or get_cache_dir()).resolve()
    removed: list[str] = []
    bytes_freed = 0
    seen: set[Path] = set()
    for target in (s_dir, c_dir):
        if target in seen or not target.exists():
            continue
        seen.add(target)
        freed = _remove_path(target)
        if not target.exists():
            removed.append(str(target))
            bytes_freed += freed

    return {
        "ok": True,
        "action": "distclean",
        "state_dir": str(s_dir),
        "cache_dir": str(c_dir),
        "removed_paths": removed,
        "bytes_freed": bytes_freed,
    }


def _run_git(args: list[str], cwd: Path, timeout: float = 2.0) -> subprocess.CompletedProcess[str] | None:
    try:
        return subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None


def check_for_updates(repo_root: Path | None = None, timeout: float = 2.0) -> dict[str, Any]:
    """Check origin HEAD against local HEAD and working-tree cleanliness safely."""
    root = repo_root or get_repo_root()
    if not (root / ".git").exists():
        return {"offline": True, "up_to_date": None, "dirty": False}

    local_proc = _run_git(["rev-parse", "HEAD"], root, timeout=timeout)
    remote_proc = _run_git(["ls-remote", "origin", "HEAD"], root, timeout=timeout)
    status_proc = _run_git(["status", "--porcelain"], root, timeout=timeout)

    dirty = bool(status_proc and status_proc.returncode == 0 and status_proc.stdout.strip())
    if (
        local_proc is None
        or local_proc.returncode != 0
        or remote_proc is None
        or remote_proc.returncode != 0
        or not remote_proc.stdout.strip()
    ):
        return {"offline": True, "up_to_date": None, "dirty": dirty}

    local_sha = local_proc.stdout.strip()
    remote_sha = remote_proc.stdout.strip().split()[0]
    return {
        "offline": False,
        "up_to_date": local_sha == remote_sha,
        "dirty": dirty,
        "local_sha": local_sha[:12],
        "remote_sha": remote_sha[:12],
    }


def apply_self_update(repo_root: Path | None = None, timeout: float = 30.0) -> tuple[int, dict[str, Any]]:
    """Run ``git pull --ff-only`` only when the working tree is clean."""
    root = repo_root or get_repo_root()
    if not (root / ".git").exists():
        return 409, {
            "ok": False,
            "error": "Esta instalação não é um repositório Git; não é possível atualizar automaticamente.",
        }

    status_proc = _run_git(["status", "--porcelain"], root, timeout=5.0)
    if status_proc is None or status_proc.returncode != 0:
        return 500, {
            "ok": False,
            "error": "Falha ao verificar o status do repositório Git.",
        }
    if status_proc.stdout.strip():
        return 409, {
            "ok": False,
            "error": "Repositório com alterações locais não salvas. Faça commit ou stash antes de atualizar.",
        }

    pull_proc = _run_git(["pull", "--ff-only"], root, timeout=timeout)
    if pull_proc is None or pull_proc.returncode != 0:
        detail = (pull_proc.stderr or pull_proc.stdout or "").strip() if pull_proc else "timeout"
        return 409, {
            "ok": False,
            "error": f"Falha ao executar git pull --ff-only: {detail}",
        }

    return 200, {
        "ok": True,
        "restarting": True,
        "output": pull_proc.stdout.strip(),
    }
