"""Hardened declarative package importer for PolyCTF tracks and challenges."""

from __future__ import annotations

import shutil
import tarfile
import tempfile
import zipfile
from pathlib import Path

from polyctf.core.security import PolyCTFSecurityError, ensure_within
from polyctf.core.tracks import TrackSpec, load_track

MAX_FILES = 256
MAX_UNPACKED_BYTES = 32 * 1024 * 1024
ALLOWED_TOP_FILES = frozenset({"track.toml", "intro.md", "dossier.md", "almanac.md", "writeup.md", "README.md"})
ALLOWED_TOP_DIRS = frozenset({"app", "leaks", "almanac", "assets", "levels"})


def _validate_rel_parts(parts: tuple[str, ...]) -> None:
    if not parts:
        raise PolyCTFSecurityError("Empty archive member path")
    for part in parts:
        if part in ("", ".", "..") or "\\" in part or chr(92) in part:
            raise PolyCTFSecurityError(f"Unsafe package path component: {part!r}")


def _validate_package_tree(root: Path) -> None:
    """Verify a staged package contains only declarative files and zero symlinks."""
    total_files = 0
    total_bytes = 0
    for item in root.rglob("*"):
        if item.is_symlink():
            raise PolyCTFSecurityError(f"Symlinks are forbidden in packages: {item.name}")
        rel = item.relative_to(root)
        _validate_rel_parts(rel.parts)
        if len(rel.parts) == 1:
            if item.is_file() and item.name not in ALLOWED_TOP_FILES:
                raise PolyCTFSecurityError(
                    f"Disallowed top-level file in declarative package: {item.name}"
                )
            if item.is_dir() and item.name not in ALLOWED_TOP_DIRS:
                raise PolyCTFSecurityError(
                    f"Disallowed top-level directory in declarative package: {item.name}"
                )
        if item.is_file():
            total_files += 1
            total_bytes += item.stat().st_size
            if total_files > MAX_FILES:
                raise PolyCTFSecurityError(f"Package exceeds {MAX_FILES} file limit")
            if total_bytes > MAX_UNPACKED_BYTES:
                raise PolyCTFSecurityError("Package exceeds 32 MiB unpacked limit")


def _extract_zip(archive: Path, stage: Path) -> None:
    total = 0
    with zipfile.ZipFile(archive, "r") as zf:
        infos = zf.infolist()
        if len(infos) > MAX_FILES:
            raise PolyCTFSecurityError(f"Archive exceeds {MAX_FILES} entries")
        for info in infos:
            if info.is_dir():
                continue
            mode = (info.external_attr >> 16) & 0o170000
            if mode == 0o120000:
                raise PolyCTFSecurityError(f"Symlink entry forbidden: {info.filename}")
            rel = Path(info.filename)
            if rel.is_absolute():
                raise PolyCTFSecurityError(f"Absolute path forbidden: {info.filename}")
            _validate_rel_parts(rel.parts)
            total += info.file_size
            if total > MAX_UNPACKED_BYTES:
                raise PolyCTFSecurityError("Archive exceeds 32 MiB unpacked limit")
            dest = ensure_within(stage, rel)
            dest.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info, "r") as src, dest.open("wb") as out:
                shutil.copyfileobj(src, out)


def _extract_tar(archive: Path, stage: Path) -> None:
    total = 0
    with tarfile.open(archive, "r:*") as tf:
        members = tf.getmembers()
        if len(members) > MAX_FILES:
            raise PolyCTFSecurityError(f"Archive exceeds {MAX_FILES} entries")
        for m in members:
            if m.isdir():
                continue
            if m.issym() or m.islnk() or not m.isfile():
                raise PolyCTFSecurityError(f"Non-regular tar member forbidden: {m.name}")
            rel = Path(m.name)
            if rel.is_absolute():
                raise PolyCTFSecurityError(f"Absolute path forbidden: {m.name}")
            _validate_rel_parts(rel.parts)
            total += m.size
            if total > MAX_UNPACKED_BYTES:
                raise PolyCTFSecurityError("Archive exceeds 32 MiB unpacked limit")
            dest = ensure_within(stage, rel)
            dest.parent.mkdir(parents=True, exist_ok=True)
            src = tf.extractfile(m)
            if src is None:
                continue
            with src, dest.open("wb") as out:
                shutil.copyfileobj(src, out)


def _locate_manifest_root(stage: Path) -> Path:
    if (stage / "track.toml").is_file():
        return stage
    children = [p for p in stage.iterdir() if p.is_dir() and not p.name.startswith(".")]
    if len(children) == 1 and (children[0] / "track.toml").is_file():
        return children[0]
    raise PolyCTFSecurityError("Package does not contain a top-level track.toml")


def import_declarative_package(source: str | Path, dest_root: Path) -> TrackSpec:
    """Safely import a declarative track or challenge from folder, .zip, or .tar.* with zero host execution."""
    src = Path(source).expanduser().resolve()
    if not src.exists():
        raise FileNotFoundError(f"Package source not found: {source}")
    dest_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="polyctf-pkg-") as tmp:
        stage = Path(tmp) / "stage"
        stage.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, stage, dirs_exist_ok=True, symlinks=True)
        elif zipfile.is_zipfile(src):
            _extract_zip(src, stage)
        elif tarfile.is_tarfile(src):
            _extract_tar(src, stage)
        else:
            raise PolyCTFSecurityError("Unsupported package format; use a folder, .zip/.polyctf.zip, or .tar.*")
        pkg_root = _locate_manifest_root(stage)
        _validate_package_tree(pkg_root)
        spec = load_track(pkg_root)
        target = ensure_within(dest_root, Path(spec.track_id))
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(pkg_root, target, symlinks=False)
        return load_track(target)
