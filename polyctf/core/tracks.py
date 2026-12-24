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

from polyctf.core.catalog import DEFAULT_MITIGATIONS, SECTIONS, VM_OS_IDS, normalize_os_id
from polyctf.core.security import (
    PolyCTFSecurityError,
    ensure_within,
    validate_git_source,
    validate_identifier,
    validate_level,
    validate_port,
    validate_safe_filename,
)

PILOT_OS_IDS = frozenset({"debian", "freebsd", "openbsd"})
VALID_MODES = frozenset({"track", "oneshot"})
VALID_RUNTIMES = frozenset({"qemu", "incus", "jail", "zone"})
VALID_HOST_OS = frozenset({"any", "linux", "freebsd", "illumos"})


def _normalize_str_tuple(raw: Any) -> tuple[str, ...]:
    if not isinstance(raw, list):
        return ()
    return tuple(str(item).strip() for item in raw if str(item).strip())


def _normalize_mitigations(raw: Any) -> dict[str, dict[str, str]]:
    if not isinstance(raw, dict):
        return {}
    result: dict[str, dict[str, str]] = {}
    for os_key, data in raw.items():
        clean_os = normalize_os_id(validate_identifier(os_key, "os_id"))
        if isinstance(data, dict):
            result[clean_os] = {str(k): str(v) for k, v in data.items()}
    return result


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
    tier: str = "foundation"
    module: str = ""
    ephemeral_containers: bool = False
    learning_goal: str = ""
    atomic_skills: tuple[str, ...] = field(default_factory=tuple)
    defense_introduced: str = ""
    remediation_note: str = ""
    mitigations: dict[str, dict[str, str]] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Serialize level metadata to a JSON-compatible dictionary."""
        data = asdict(self)
        data["hints"] = list(self.hints)
        data["atomic_skills"] = list(self.atomic_skills)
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
    section: str = "vms"
    runtime: str = "qemu"
    host_os: str = "any"
    primary_os: str = ""
    style: str = "classic"
    unlock_writeup_on_solve: bool = True
    writeup_path: Path | None = None
    mode: str = "track"
    flag_prefix: str = "POLYCTF"
    dossier_path: Path | None = None
    leaks_dir: Path | None = None
    leak_files: tuple[str, ...] = field(default_factory=tuple)
    almanac_path: Path | None = None
    almanac_volumes: tuple[str, ...] = field(default_factory=tuple)
    verifier_path: Path | None = None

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
            "section": self.section,
            "runtime": self.runtime,
            "host_os": self.host_os,
            "primary_os": self.primary_os,
            "style": self.style,
            "unlock_writeup_on_solve": self.unlock_writeup_on_solve,
            "mode": self.mode,
            "flag_prefix": self.flag_prefix,
            "has_writeup": bool(self.writeup_path and self.writeup_path.is_file()),
            "has_dossier": bool(self.dossier_path and self.dossier_path.is_file()),
            "leak_files": list(self.leak_files),
            "has_almanac": bool((self.almanac_path and self.almanac_path.is_file()) or self.almanac_volumes),
            "almanac_volumes": list(self.almanac_volumes),
            "has_verifier": bool(self.verifier_path and self.verifier_path.is_file()),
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
    normalized_oses: list[str] = []
    for item in raw_oses:
        norm = normalize_os_id(validate_identifier(item, "os_id"))
        if norm not in normalized_oses:
            normalized_oses.append(norm)
    supported_oses = tuple(normalized_oses)

    section = str(meta.get("section", "vms")).strip().lower()
    if section not in SECTIONS:
        section = "vms"
    runtime = str(meta.get("runtime", "qemu")).strip().lower()
    if runtime not in VALID_RUNTIMES:
        runtime = "qemu"
    host_os = str(meta.get("host_os", "any")).strip().lower()
    if host_os not in VALID_HOST_OS:
        host_os = "any"
    raw_primary = str(meta.get("primary_os", "")).strip()
    primary_os = normalize_os_id(validate_identifier(raw_primary, "primary_os")) if raw_primary else ""
    style = str(meta.get("style", "classic")).strip() or "classic"
    unlock_writeup = bool(meta.get("unlock_writeup_on_solve", True))

    mode = str(meta.get("mode", "track")).strip().lower()
    if mode not in VALID_MODES:
        raise PolyCTFSecurityError(f"Invalid track.mode: {mode!r}; use 'track' or 'oneshot'")
    flags_cfg = raw.get("flags", {})
    dynamic_dir = str(flags_cfg.get("dynamic_dir", "/var/lib/polyctf")).strip()
    env_override = str(flags_cfg.get("env_override", "POLYCTF_FLAG_DIR")).strip()
    flag_prefix = str(flags_cfg.get("prefix", "POLYCTF")).strip().upper() or "POLYCTF"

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
        hints = _normalize_str_tuple(entry.get("hints", []))
        raw_notes = entry.get("os_notes", {})
        os_notes: dict[str, str] = {}
        if isinstance(raw_notes, dict):
            for k, v in raw_notes.items():
                clean_k = normalize_os_id(validate_identifier(k, "os_id"))
                os_notes[clean_k] = str(v)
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
                tier=str(entry.get("tier", "foundation")).strip() or "foundation",
                module=str(entry.get("module", "")).strip(),
                ephemeral_containers=bool(entry.get("ephemeral_containers", False)),
                learning_goal=str(entry.get("learning_goal", "")).strip(),
                atomic_skills=_normalize_str_tuple(entry.get("atomic_skills", [])),
                defense_introduced=str(entry.get("defense_introduced", "")).strip(),
                remediation_note=str(entry.get("remediation_note", "")).strip(),
                mitigations=_normalize_mitigations(entry.get("mitigations", {})),
            )
        )
    levels.sort(key=lambda item: item.number)
    resolved_root = track_dir.resolve()
    candidate_writeup = ensure_within(resolved_root, Path("writeup.md"))
    writeup_path = candidate_writeup if candidate_writeup.is_file() else None
    candidate_dossier = ensure_within(resolved_root, Path("dossier.md"))
    dossier_path = candidate_dossier if candidate_dossier.is_file() else None
    candidate_leaks = ensure_within(resolved_root, Path("leaks"))
    leaks_dir = candidate_leaks if candidate_leaks.is_dir() else None
    leak_files: tuple[str, ...] = ()
    if leaks_dir is not None:
        leak_files = tuple(sorted(p.name for p in leaks_dir.iterdir() if p.is_file() and not p.is_symlink()))
    candidate_almanac = ensure_within(resolved_root, Path("almanac.md"))
    almanac_path = candidate_almanac if candidate_almanac.is_file() else None
    candidate_almanac_dir = ensure_within(resolved_root, Path("almanac"))
    almanac_volumes: tuple[str, ...] = ()
    if candidate_almanac_dir.is_dir():
        almanac_volumes = tuple(
            sorted(p.name for p in candidate_almanac_dir.iterdir() if p.is_file() and not p.is_symlink() and p.suffix == ".md")
        )
    verifier_path: Path | None = None
    for vname in ("verify.py", "solve.sh"):
        cand_v = ensure_within(resolved_root, Path(vname))
        if cand_v.is_file():
            verifier_path = cand_v
            break
    return TrackSpec(
        track_id=track_id,
        codename=codename,
        summary=summary,
        version=version,
        supported_oses=supported_oses,
        dynamic_flag_dir=dynamic_dir,
        flag_env_override=env_override,
        levels=tuple(levels),
        root_dir=resolved_root,
        section=section,
        runtime=runtime,
        host_os=host_os,
        primary_os=primary_os,
        style=style,
        unlock_writeup_on_solve=unlock_writeup,
        writeup_path=writeup_path,
        mode=mode,
        flag_prefix=flag_prefix,
        dossier_path=dossier_path,
        leaks_dir=leaks_dir,
        leak_files=leak_files,
        almanac_path=almanac_path,
        almanac_volumes=almanac_volumes,
        verifier_path=verifier_path,
    )


def compare_track_oses(track: TrackSpec, os_ids: list[str] | None = None) -> dict[str, Any]:
    """Build a structured cross-OS comparison table for a track."""
    if os_ids:
        selected = [normalize_os_id(validate_identifier(item, "os_id")) for item in os_ids]
    else:
        selected = list(track.supported_oses) if track.supported_oses else list(VM_OS_IDS)
    deduped: list[str] = []
    for item in selected:
        if item not in deduped:
            deduped.append(item)
    rows: list[dict[str, Any]] = []
    for lvl in track.levels:
        per_os: dict[str, dict[str, Any]] = {}
        for os_id in deduped:
            base_mit = dict(DEFAULT_MITIGATIONS.get(os_id, {}))
            lvl_mit = lvl.mitigations.get(os_id, {})
            merged_mit = {**base_mit, **lvl_mit}
            per_os[os_id] = {
                "note": lvl.os_notes.get(os_id, ""),
                "mitigations": merged_mit,
            }
        rows.append(
            {
                "level": lvl.number,
                "title": lvl.title,
                "category": lvl.category,
                "tier": lvl.tier,
                "module": lvl.module,
                "ephemeral_containers": lvl.ephemeral_containers,
                "os_data": per_os,
            }
        )
    return {
        "track_id": track.track_id,
        "codename": track.codename,
        "section": track.section,
        "runtime": track.runtime,
        "os_ids": deduped,
        "levels": rows,
    }


def read_track_writeup(track: TrackSpec) -> str:
    """Safely read a track writeup.md inside track.root_dir if present."""
    target = ensure_within(track.root_dir, Path("writeup.md"))
    if not target.is_file():
        return ""
    return target.read_text(encoding="utf-8")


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


def import_track_pack(source: str, dest_root: Path, timeout: int = 120) -> TrackSpec:
    """Safely import a Track Pack from a local directory or hardened Git URL.

    Git subprocesses are bounded by ``timeout`` seconds.
    """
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
            subprocess.run(cmd, check=True, env=env, capture_output=True, text=True, timeout=timeout)
        spec = load_track(stage)
        target = ensure_within(dest_root, Path(spec.track_id))
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(stage, target, symlinks=False)
        return load_track(target)


def read_track_dossier(track: TrackSpec) -> str:
    """Safely read a track dossier.md inside track.root_dir if present."""
    target = ensure_within(track.root_dir, Path("dossier.md"))
    if not target.is_file():
        return ""
    return target.read_text(encoding="utf-8")


def read_track_almanac(track: TrackSpec, volume: str | None = None) -> tuple[str, str]:
    """Safely read almanac.md or a named volume inside almanac/."""
    if volume:
        clean_vol = Path(volume).name
        if clean_vol != volume or not clean_vol.endswith(".md"):
            raise PolyCTFSecurityError(f"Invalid almanac volume: {volume!r}")
        target = ensure_within(track.root_dir, Path("almanac") / clean_vol)
        if not target.is_file():
            raise FileNotFoundError(f"Almanac volume not found: {clean_vol}")
        return (clean_vol, target.read_text(encoding="utf-8"))
    if track.almanac_path and track.almanac_path.is_file():
        return ("almanac.md", track.almanac_path.read_text(encoding="utf-8"))
    if track.almanac_volumes:
        first = track.almanac_volumes[0]
        target = ensure_within(track.root_dir, Path("almanac") / first)
        return (first, target.read_text(encoding="utf-8"))
    return ("", "")


def read_track_leak(track: TrackSpec, filename: str) -> bytes:
    """Safely read a leaked artifact file from track.root_dir/leaks/."""
    clean_name = validate_safe_filename(filename)
    if clean_name not in track.leak_files:
        raise FileNotFoundError(f"Leak artifact not found: {filename}")
    target = ensure_within(track.root_dir, Path("leaks") / clean_name)
    return target.read_bytes()
