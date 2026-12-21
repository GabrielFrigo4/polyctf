"""High-level PolyCTF orchestration engine shared by CLI and local Web UI."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any

from polyctf.core.cloudinit import build_seed_iso, render_seed_files, render_serial_bootstrap
from polyctf.core.flags import generate_track_flags, load_or_create_secret, verify_flag
from polyctf.core.hypervisor import (
    VmLaunchSpec,
    allocate_loopback_ports,
    build_qemu_cmd,
    detect_host_accel,
    doctor,
    stop_vm_pid,
)
from polyctf.core.images import base_image_path, create_cow_overlay, get_image_spec
from polyctf.core.security import PolyCTFSecurityError, validate_identifier, validate_level
from polyctf.core.state import StateStore, get_data_dir
from polyctf.core.tracks import TrackSpec, discover_tracks, import_track_pack


class PolyCTFEngine:
    """Facade coordinating tracks, dynamic flags, VM lifecycle, and SQLite state."""

    def __init__(self, data_dir: Path | None = None, extra_track_dirs: list[Path] | None = None) -> None:
        self.data_dir = (data_dir or get_data_dir()).resolve()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.images_dir = self.data_dir / "images"
        self.instances_dir = self.data_dir / "instances"
        self.user_tracks_dir = self.data_dir / "tracks"
        self.store = StateStore(self.data_dir / "state.db")
        self.secret = load_or_create_secret(self.data_dir)
        self._extra_track_dirs = [self.user_tracks_dir] + (extra_track_dirs or [])

    def run_doctor(self) -> dict[str, Any]:
        """Return host readiness, hypervisor capabilities, and data paths."""
        info = doctor()
        info["data_dir"] = str(self.data_dir)
        return info

    def list_tracks(self) -> list[TrackSpec]:
        """Return all discovered built-in and imported Track Packs."""
        return list(discover_tracks(self._extra_track_dirs).values())

    def get_track(self, track_id: str) -> TrackSpec:
        """Fetch a single validated TrackSpec by ID."""
        clean = validate_identifier(track_id, "track_id")
        tracks = discover_tracks(self._extra_track_dirs)
        if clean not in tracks:
            raise KeyError(f"Unknown track: {clean}")
        return tracks[clean]

    def import_track(self, source: str) -> TrackSpec:
        """Safely import a Track Pack and register it in SQLite state."""
        spec = import_track_pack(source, self.user_tracks_dir)
        self.store.register_imported_track(spec.track_id, source, spec.root_dir)
        return spec

    def state_snapshot(self) -> dict[str, Any]:
        """Reconcile stale PIDs and return current score, solves, and instances."""
        self.store.reconcile_stale_pids()
        return {
            "score": self.store.total_score(),
            "solves": self.store.get_solves(),
            "instances": self.store.list_instances(),
        }

    def submit_flag(self, track_id: str, os_id: str, level: int, flag: str) -> dict[str, Any]:
        """Verify a submitted flag in constant time and record points if valid."""
        track = self.get_track(track_id)
        clean_os = validate_identifier(os_id, "os_id")
        if clean_os not in track.supported_oses:
            raise PolyCTFSecurityError(f"OS {clean_os!r} is not supported by track {track.track_id!r}")
        lvl_spec = track.get_level(validate_level(level))
        ok = verify_flag(flag, track.track_id, clean_os, lvl_spec.number, self.secret)
        already_solved = False
        if ok:
            created = self.store.record_solve(track.track_id, clean_os, lvl_spec.number, lvl_spec.points)
            already_solved = not created
        return {
            "valid": ok,
            "already_solved": already_solved,
            "points": lvl_spec.points if ok else 0,
            "total_score": self.store.total_score(),
        }

    def up_vm(
        self,
        track_id: str,
        os_id: str,
        dry_run: bool = False,
        ram_mb: int = 1024,
        cpus: int = 2,
    ) -> dict[str, Any]:
        """Prepare CoW overlay, NoCloud seed with dynamic flags, and launch or dry-run VM."""
        track = self.get_track(track_id)
        clean_os = validate_identifier(os_id, "os_id")
        if clean_os not in track.supported_oses:
            raise PolyCTFSecurityError(f"OS {clean_os!r} not supported by {track.track_id}")
        img_spec = get_image_spec(clean_os)
        inst_dir = self.instances_dir / track.track_id / clean_os
        inst_dir.mkdir(parents=True, exist_ok=True)
        overlay = inst_dir / "overlay.qcow2"
        seed = inst_dir / "seed.iso"

        flag_map = generate_track_flags(
            track.track_id,
            clean_os,
            [lvl.number for lvl in track.levels],
            self.secret,
        )
        flag_files = {lvl.flag_file: flag_map[lvl.number] for lvl in track.levels}
        provision_script = self._load_provision_script(track, clean_os)
        seed_files = render_seed_files(
            instance_id=f"polyctf-{track.track_id}-{clean_os}",
            hostname=f"{track.track_id}-{clean_os}",
            flag_dir=track.dynamic_flag_dir,
            flag_files=flag_files,
            provision_script=provision_script,
        )
        _, iso_backend = build_seed_iso(seed_files, seed)

        guest_ports = sorted({22, *(lvl.port for lvl in track.levels)})
        ports = allocate_loopback_ports(guest_ports)
        accel, _ = detect_host_accel()
        launch_spec = VmLaunchSpec(
            track_id=track.track_id,
            os_id=clean_os,
            overlay_path=overlay,
            seed_path=seed,
            runtime_dir=inst_dir,
            port_forwards=ports,
            ram_mb=ram_mb,
            cpus=cpus,
            uefi_required=img_spec.uefi_required,
            accel=accel,
        )
        cmd = build_qemu_cmd(launch_spec)
        vm_name = f"polyctf-{track.track_id}-{clean_os}"
        serial_sock = str(inst_dir / f"{vm_name}.serial.sock")
        monitor_sock = str(inst_dir / f"{vm_name}.monitor.sock")

        pid: int | None = None
        status = "dry-run"
        if not dry_run:
            base_img = base_image_path(self.images_dir, clean_os)
            create_cow_overlay(base_img, overlay)
            if not shutil.which(launch_spec.qemu_binary):
                raise FileNotFoundError(f"Missing hypervisor binary: {launch_spec.qemu_binary}")
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            pid = proc.pid
            status = "running"

        record = {
            "track_id": track.track_id,
            "os_id": clean_os,
            "pid": pid,
            "status": status,
            "overlay_path": str(overlay),
            "seed_path": str(seed),
            "ports": {str(k): v for k, v in ports.items()},
            "serial_sock": serial_sock,
            "monitor_sock": monitor_sock,
        }
        self.store.upsert_instance(record)
        return {
            **record,
            "iso_backend": iso_backend,
            "qemu_cmd": cmd,
            "ssh_command": f"ssh -p {ports[22]} {img_spec.default_user}@127.0.0.1",
            "serial_bootstrap": render_serial_bootstrap(track.dynamic_flag_dir, flag_files)
            if img_spec.cloudinit_impl == "serial-bootstrap"
            else None,
        }

    def down_vm(self, track_id: str, os_id: str) -> dict[str, Any]:
        """Stop a running VM instance cleanly and update its SQLite status."""
        clean_track = validate_identifier(track_id, "track_id")
        clean_os = validate_identifier(os_id, "os_id")
        existing = self.store.get_instance(clean_track, clean_os)
        stopped = False
        if existing:
            stopped = stop_vm_pid(existing.get("pid"))
            existing["pid"] = None
            existing["status"] = "stopped"
            self.store.upsert_instance(existing)
        return {"track_id": clean_track, "os_id": clean_os, "stopped": stopped}

    def reset_vm(self, track_id: str, os_id: str, dry_run: bool = False) -> dict[str, Any]:
        """Stop an instance, discard its CoW overlay and seed ISO, and recreate cleanly."""
        self.down_vm(track_id, os_id)
        inst_dir = self.instances_dir / validate_identifier(track_id, "track_id") / validate_identifier(os_id, "os_id")
        for artifact in ("overlay.qcow2", "seed.iso"):
            path = inst_dir / artifact
            if path.exists():
                path.unlink()
        return self.up_vm(track_id, os_id, dry_run=dry_run)

    @staticmethod
    def _load_provision_script(track: TrackSpec, os_id: str) -> str:
        mapping = {
            "debian64": "provision_debian.sh",
            "freebsd": "provision_freebsd.sh",
            "openbsd": "provision_openbsd.sh",
        }
        script_name = mapping.get(os_id)
        if not script_name:
            return ""
        candidate = track.root_dir / "level2_host" / script_name
        return candidate.read_text(encoding="utf-8") if candidate.is_file() else ""
