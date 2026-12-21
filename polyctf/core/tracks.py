"""Declarative Track Pack loader and hardened importer using stdlib tomllib."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import tomllib
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from polyctf.core.security import (
    PolyCTFSecurityError,
    ensure_within,
    validate_git_source,
    validate_identifier,
    validate_level,
    validate_port,
)

PILOT_OS_IDS = frozenset({"debian64", "freebsd", "openbsd"})


@dataclass(frozen=True)
class LevelSpec:
    """Declarative specification of a single CTF challenge level."""

    number: int
    title: str
    category: str
    port: int
    points: int
    flag_file: str
    briefing: str
    hints: tuple[str, ...] = field(default_factory=tuple)
    os_notes: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Serialize level metadata to a JSON-compatible dictionary."""
        data = asdict(self)
        data["hints"] = list(self.hints)
        return data


@dataclass(frozen=True)
class TrackSpec:
    """Validated Track Pack loaded from a track.toml manifest."""

    track_id: str
    codename: str
    summary: str
    version: str
    supported_oses: tuple[str, ...]
    dynamic_flag_dir: str
    flag_env_override: str
    levels: tuple[LevelSpec, ...]
    root_dir: Path

    def to_dict(self) -> dict[str, Any]:
        """Serialize track metadata to a JSON-compatible dictionary."""
        return {
            "id": self.track_id,
            "codename": self.codename,
            "summary": self.summary,
            "version": self.version,
            "supported_oses": list(self.supported_oses),
            "dynamic_flag_dir": self.dynamic_flag_dir,
            "flag_env_override": self.flag_env_override,
            "levels": [lvl.to_dict() for lvl in self.levels],
        }

    def get_level(self, number: int) -> LevelSpec:
        """Return the LevelSpec matching a validated level number."""
        target = validate_level(number)
        for lvl in self.levels:
            if lvl.number == target:
                return lvl
        raise KeyError(f"Level {target} not found in track {self.track_id}")


def load_track(track_dir: Path) -> TrackSpec:
    """Load and validate a TrackSpec from <track_dir>/track.toml."""
    manifest_path = ensure_within(track_dir, Path("track.toml"))
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing track manifest: {manifest_path}")
    with manifest_path.open("rb") as fp:
        raw = tomllib.load(fp)
    meta = raw.get("track")
    if not isinstance(meta, dict):
        raise PolyCTFSecurityError("track.toml missing [track] table")
    track_id = validate_identifier(meta.get("id"), "track.id")
    codename = str(meta.get("codename", track_id)).strip()
    summary = str(meta.get("summary", "")).strip()
    version = str(meta.get("version", "1.0")).strip()
    raw_oses = meta.get("supported_oses", [])
    if not isinstance(raw_oses, list) or not raw_oses:
        raise PolyCTFSecurityError("track.supported_oses must be a non-empty list")
    supported_oses = tuple(validate_identifier(o, "os_id") for o in raw_oses)

    flags_cfg = raw.get("flags", {})
    dynamic_dir = str(flags_cfg.get("dynamic_dir", "/var/lib/polyctf")).strip()
    env_override = str(flags_cfg.get("env_override", "POLYCTF_FLAG_DIR")).strip()

    raw_levels = raw.get("levels", [])
    if not isinstance(raw_levels, list) or not raw_levels:
        raise PolyCTFSecurityError("track.toml must declare at least one [[levels]] entry")
    seen_levels: set[int] = set()
    levels: list[LevelSpec] = []
    for entry in raw_levels:
        if not isinstance(entry, dict):
            raise PolyCTFSecurityError("Each [[levels]] entry must be a table")
        num = validate_level(entry.get("number"))
        if num in seen_levels:
            raise PolyCTFSecurityError(f"Duplicate level number: {num}")
        seen_levels.add(num)
        port = validate_port(entry.get("port"), "level.port")
        points = int(entry.get("points", 100))
        if points < 1 or points > 10000:
            raise PolyCTFSecurityError(f"Invalid points for level {num}: {points}")
        flag_file = str(entry.get("flag_file", f"flag{num}.txt")).strip()
        if "/" in flag_file or "\\" in flag_file or ".." in flag_file:
            raise PolyCTFSecurityError(f"Invalid flag_file: {flag_file!r}")
        raw_hints = entry.get("hints", [])
        hints = tuple(str(h) for h in raw_hints) if isinstance(raw_hints, list) else ()
        raw_notes = entry.get("os_notes", {})
        os_notes = {
            validate_identifier(k, "os_id"): str(v)
            for k, v in (raw_notes.items() if isinstance(raw_notes, dict) else [])
        }
        levels.append(
            LevelSpec(
                number=num,
                title=str(entry.get("title", f"Level {num}")).strip(),
                category=str(entry.get("category", "misc")).strip(),
                port=port,
                points=points,
                flag_file=flag_file,
                briefing=str(entry.get("briefing", "")).strip(),
                hints=hints,
                os_notes=os_notes,
            )
        )
    levels.sort(key=lambda item: item.number)
    return TrackSpec(
        track_id=track_id,
        codename=codename,
        summary=summary,
        version=version,
        supported_oses=supported_oses,
        dynamic_flag_dir=dynamic_dir,
        flag_env_override=env_override,
        levels=tuple(levels),
        root_dir=track_dir.resolve(),
    )


def builtin_tracks_dir() -> Path:
    """Return the built-in tracks directory shipped alongside the repository."""
    return Path(__file__).resolve().parents[2] / "tracks"


def discover_tracks(extra_dirs: list[Path] | None = None) -> dict[str, TrackSpec]:
    """Discover all valid Track Packs across built-in and user directories."""
    roots: list[Path] = [builtin_tracks_dir()]
    if extra_dirs:
        roots.extend(extra_dirs)
    found: dict[str, TrackSpec] = {}
    for root in roots:
        if not root.is_dir():
            continue
        for child in sorted(root.iterdir()):
            if child.is_dir() and (child / "track.toml").is_file():
                spec = load_track(child)
                found[spec.track_id] = spec
    return found


def import_track_pack(source: str, dest_root: Path) -> TrackSpec:
    """Safely import a Track Pack from a local directory or hardened Git URL."""
    kind, normalized = validate_git_source(source)
    dest_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="polyctf-import-") as tmp:
        stage = Path(tmp) / "stage"
        if kind == "local":
            shutil.copytree(normalized, stage, symlinks=False)
        else:
            env = os.environ.copy()
            env["GIT_ALLOW_PROTOCOL"] = "https:ssh"
            cmd = [
                "git",
                "-c",
                "core.hooksPath=/dev/null",
                "-c",
                "core.symlinks=false",
                "clone",
                "--depth",
                "1",
                "--",
                normalized,
                str(stage),
            ]
            subprocess.run(cmd, check=True, env=env, capture_output=True, text=True)
        spec = load_track(stage)
        target = ensure_within(dest_root, Path(spec.track_id))
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(stage, target, symlinks=False)
        return load_track(target)
