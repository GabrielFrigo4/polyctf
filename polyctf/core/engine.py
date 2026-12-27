"""High-level PolyCTF orchestration engine shared by CLI and local Web UI."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from polyctf.core.attackbox import (
    AttackBoxSpec,
    build_attackbox_plan,
    default_attackbox_plan,
    format_attackbox_commands,
    render_attackbox_userdata,
)
from polyctf.core.catalog import (
    CONTAINER_PROFILES,
    OS_METADATA,
    get_catalog_payload,
    normalize_os_id,
)
from polyctf.core.cloudinit import build_seed_iso, render_seed_files, render_serial_bootstrap
from polyctf.core.containers import (
    ContainerLaunchSpec,
    build_container_cmd,
    detect_container_host,
    ensure_incus_network,
    partition_runtimes_by_host,
    probe_container_runtimes,
    resolve_incus_image,
    run_container_cmd,
    stop_container_cmd,
)
from polyctf.core.flags import generate_track_flags, load_or_create_secret, verify_flag
from polyctf.core.hypervisor import (
    VmLaunchSpec,
    _is_windows,
    allocate_loopback_ports,
    build_bhyve_cmd,
    build_qemu_cmd,
    build_vmm_cmd,
    default_vm_runtime,
    detect_host_accel,
    doctor,
    resolve_unix_socket_path,
    stop_vm_pid,
)
from polyctf.core.images import base_image_path, create_cow_overlay, get_image_spec
from polyctf.core.isa import detect_cpu_isa, is_isa_compatible
from polyctf.core.lifecycle import clean_runtime, distclean_runtime
from polyctf.core.paths import get_cache_dir, get_state_dir
from polyctf.core.security import PolyCTFSecurityError, validate_identifier, validate_level
from polyctf.core.state import StateStore
from polyctf.core.tracks import (
    TrackSpec,
    builtin_tracks_dir,
    compare_track_oses,
    discover_tracks,
    import_track_pack,
    read_track_almanac,
    read_track_cover,
    read_track_dossier,
    read_track_leak,
    read_track_tutorial,
    read_track_writeup,
)


def _extract_tcp_endpoint(cmd: list[str], flag: str) -> str:
    """Return the ``127.0.0.1:<port>`` endpoint of the QEMU ``tcp:`` argument following ``flag``."""
    for idx, token in enumerate(cmd[:-1]):
        if token == flag and cmd[idx + 1].startswith("tcp:"):
            return cmd[idx + 1][4:].split(",", 1)[0]
    return ""


class PolyCTFEngine:
    """Facade coordinating tracks, dynamic flags, VM/container lifecycle, AttackBox, and SQLite state."""

    def __init__(
        self,
        data_dir: Path | None = None,
        extra_track_dirs: list[Path] | None = None,
        cache_dir: Path | None = None,
    ) -> None:
        self.data_dir = (data_dir or get_state_dir()).resolve()
        self.state_dir = self.data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        if cache_dir is not None:
            self.cache_dir = cache_dir.resolve()
        elif data_dir is None:
            self.cache_dir = get_cache_dir().resolve()
        else:
            self.cache_dir = (self.data_dir / "cache").resolve()
        self.images_dir = (self.cache_dir / "images") if data_dir is None else (self.data_dir / "images")
        self.instances_dir = self.data_dir / "instances"
        self.logs_dir = self.data_dir / "logs"
        self.reports_dir = self.data_dir / "reports"
        self.user_tracks_dir = self.data_dir / "tracks"
        self.store = StateStore(self.data_dir / "state.db")
        self.secret = load_or_create_secret(self.data_dir)
        self._extra_track_dirs = [self.user_tracks_dir] + (extra_track_dirs or [])

    def clean(self, runtime_log: Path | None = None) -> dict[str, Any]:
        """Remove logs, temp artifacts, and caches while preserving user progress and imported tracks."""
        return clean_runtime(state_dir=self.state_dir, cache_dir=self.cache_dir, runtime_log=runtime_log)

    def distclean(self) -> dict[str, Any]:
        """Completely wipe user state and caches."""
        return distclean_runtime(state_dir=self.state_dir, cache_dir=self.cache_dir)

    def run_doctor(self) -> dict[str, Any]:
        """Return host readiness, hypervisor and container capabilities, CPU ISA, and data paths."""
        info = doctor()
        host_os = detect_container_host()
        probed = probe_container_runtimes()
        host_ct, other_ct = partition_runtimes_by_host(probed, host_os)
        merged_runtimes = dict(info.get("runtimes") or {})
        merged_other = dict(info.get("other_host_runtimes") or {})
        for name, avail in host_ct.items():
            merged_runtimes.setdefault(name, avail)
        for name, avail in other_ct.items():
            merged_other.setdefault(name, avail)

        cpu_isa_raw = dict(detect_cpu_isa())
        host_isa_level = str(cpu_isa_raw.get("isa_level", ""))
        cpu_isa_raw.setdefault("level", host_isa_level)
        cpu_isa_raw.setdefault("flags", list(cpu_isa_raw.get("features", [])))

        incompatible_tracks: list[str] = []
        for trk in discover_tracks(self._extra_track_dirs).values():
            min_isa = trk.constraints.min_isa
            if min_isa:
                ok, _ = is_isa_compatible(host_isa_level, min_isa)
                if not ok:
                    incompatible_tracks.append(f"{trk.track_id} ({min_isa})")
        isa_warning: str | None = None
        if incompatible_tracks:
            isa_warning = (
                f"CPU do host ({host_isa_level or 'desconhecida'}) abaixo do min_isa exigido por: "
                + ", ".join(sorted(incompatible_tracks))
            )

        profile = CONTAINER_PROFILES.get(host_os)
        info["data_dir"] = str(self.data_dir)
        info["state_dir"] = str(self.state_dir)
        info["cache_dir"] = str(self.cache_dir)
        info["host_os"] = host_os
        info["cpu_isa"] = cpu_isa_raw
        info["runtimes"] = merged_runtimes
        info["other_host_runtimes"] = merged_other
        info["container_runtimes"] = merged_runtimes
        info["container_profile"] = profile
        info["isa_warning"] = isa_warning
        return info

    def evaluate_track_compatibility(
        self,
        track: TrackSpec | str,
        host_isa: str | None = None,
    ) -> dict[str, Any]:
        """Evaluate track [target.constraints] against host CPU ISA and target OS metadata."""
        spec = self.get_track(track) if isinstance(track, str) else track
        detected = detect_cpu_isa() if host_isa is None else {"isa_level": host_isa}
        effective_host_isa = str(detected.get("isa_level", ""))
        warnings: list[str] = []
        blockers: list[str] = []

        min_isa = spec.constraints.min_isa
        target_os_base = spec.target_os.split(":", 1)[0].strip().lower() if spec.target_os else ""
        os_meta = OS_METADATA.get(target_os_base) if target_os_base else None
        if not min_isa and os_meta:
            min_isa = os_meta.get("min_isa", "")

        if min_isa:
            ok, reason = is_isa_compatible(effective_host_isa, min_isa)
            if not ok:
                blockers.append(reason)

        if spec.constraints.families:
            allowed_fams = set(spec.constraints.families)
            if os_meta and os_meta.get("family") not in allowed_fams:
                blockers.append(
                    f"Target OS {target_os_base} family '{os_meta.get('family')}' "
                    f"not in allowed families {sorted(allowed_fams)}."
                )
            elif not os_meta:
                warnings.append(
                    f"Track restricts target families to {sorted(allowed_fams)}; verify selected OS matches."
                )

        if spec.constraints.init and spec.constraints.init != "any":
            req_init = spec.constraints.init
            if os_meta and os_meta.get("init") != req_init:
                blockers.append(
                    f"Target OS {target_os_base} uses init '{os_meta.get('init')}', "
                    f"but track requires '{req_init}'."
                )
            elif not os_meta:
                warnings.append(
                    f"Track requires init '{req_init}'; verify selected OS matches."
                )

        return {
            "compatible": len(blockers) == 0,
            "warnings": warnings,
            "blockers": blockers,
            "host_isa": effective_host_isa,
            "min_isa": min_isa,
        }

    def get_track_cover(self, track_id: str) -> bytes | None:
        """Return raw cover image bytes for a track if present."""
        return read_track_cover(self.get_track(track_id))

    def get_track_tutorial(self, track_id: str, level: int | str) -> str | None:
        """Return per-level tutorial markdown text for a track if present."""
        return read_track_tutorial(self.get_track(track_id), level)

    def run_doctor_smoke(self, timeout_sec: float = 5.0) -> dict[str, Any]:
        """Run a safe, non-destructive live self-test of the local host environment."""
        from polyctf.core.smoke import run_doctor_smoke

        return run_doctor_smoke(self.data_dir, timeout_sec=timeout_sec)

    def get_catalog(self) -> dict[str, Any]:
        """Return the canonical catalog payload enriched with detected host info."""
        payload = dict(get_catalog_payload())
        payload["detected_host_os"] = detect_container_host()
        payload["container_runtimes"] = probe_container_runtimes()
        return payload

    def list_tracks(
        self,
        section: str | None = None,
        os_id: str | None = None,
        host_os: str | None = None,
        mode: str | None = None,
        difficulty: str | None = None,
        focus: str | None = None,
    ) -> list[TrackSpec]:
        """Return discovered Track Packs filtered optionally by section, OS, host OS, mode, difficulty, and focus."""
        tracks = list(discover_tracks(self._extra_track_dirs).values())
        if section:
            clean_sec = validate_identifier(section, "section")
            tracks = [t for t in tracks if t.section == clean_sec]
        if os_id:
            clean_os = normalize_os_id(validate_identifier(os_id, "os_id"))
            tracks = [t for t in tracks if clean_os in t.supported_oses or t.primary_os == clean_os]
        if host_os:
            clean_host = host_os.strip().lower()
            tracks = [t for t in tracks if t.host_os in ("any", clean_host)]
        if mode:
            clean_mode = mode.strip().lower()
            tracks = [t for t in tracks if t.mode == clean_mode]
        if difficulty:
            clean_diff = difficulty.strip().lower()
            tracks = [t for t in tracks if t.difficulty == clean_diff]
        if focus:
            clean_focus = focus.strip().lower()
            tracks = [t for t in tracks if clean_focus in t.focus]
        diff_order = {"sandbox": 0, "tutorial": 1, "easy": 2, "medium": 3, "hard": 4}
        tracks.sort(key=lambda t: (diff_order.get(t.difficulty, 99), t.codename.lower(), t.track_id))
        return tracks

    def get_track(self, track_id: str) -> TrackSpec:
        """Fetch a single validated TrackSpec by ID."""
        clean = validate_identifier(track_id, "track_id")
        tracks = discover_tracks(self._extra_track_dirs)
        if clean not in tracks:
            raise KeyError(f"Unknown track: {clean}")
        return tracks[clean]

    def compare_track(self, track_id: str, os_ids: list[str] | None = None) -> dict[str, Any]:
        """Return a cross-OS comparison table for the requested track."""
        track = self.get_track(track_id)
        return compare_track_oses(track, os_ids=os_ids)

    def get_writeup(
        self,
        track_id: str,
        os_id: str,
        level: int,
        reveal: bool = False,
    ) -> dict[str, Any]:
        """Return the track writeup when the level is solved or reveal is explicitly True."""
        track = self.get_track(track_id)
        clean_os = normalize_os_id(validate_identifier(os_id, "os_id"))
        clean_level = validate_level(level)
        solved = self.store.is_level_solved(track.track_id, clean_os, clean_level)
        unlocked = solved or reveal or (not track.unlock_writeup_on_solve)
        content = read_track_writeup(track) if unlocked else ""
        return {
            "track_id": track.track_id,
            "os_id": clean_os,
            "level": clean_level,
            "solved": solved,
            "unlocked": unlocked,
            "has_writeup": bool(track.writeup_path and track.writeup_path.is_file()),
            "content": content,
        }

    def get_dossier(self, track_id: str) -> dict[str, Any]:
        """Return the in-universe pre-engagement dossier and leak file list for a track."""
        track = self.get_track(track_id)
        return {
            "track_id": track.track_id,
            "has_dossier": bool(track.dossier_path and track.dossier_path.is_file()),
            "content": read_track_dossier(track),
            "leak_files": list(track.leak_files),
        }

    def get_almanac(self, track_id: str, volume: str | None = None) -> dict[str, Any]:
        """Return the non-spoiler technical almanac (single file or volume)."""
        track = self.get_track(track_id)
        active_vol, content = read_track_almanac(track, volume=volume)
        return {
            "track_id": track.track_id,
            "has_almanac": bool(active_vol),
            "volume": active_vol,
            "volumes": list(track.almanac_volumes),
            "content": content,
        }

    def get_leak_file(self, track_id: str, filename: str) -> tuple[str, bytes]:
        """Return raw bytes for a safe leak artifact inside a track."""
        track = self.get_track(track_id)
        return (filename, read_track_leak(track, filename))

    def verify_track(self, track_id: str, timeout: int = 60, builtin_only: bool = False) -> dict[str, Any]:
        """Run a track's automated solvability verifier in an isolated environment.

        When ``builtin_only`` is true, the track must live under the built-in tracks
        directory; otherwise ``PolyCTFSecurityError`` is raised.
        """
        import os as _os
        import sys as _sys

        track = self.get_track(track_id)
        if builtin_only and not track.root_dir.resolve().is_relative_to(builtin_tracks_dir().resolve()):
            raise PolyCTFSecurityError(f"Track {track.track_id!r} is not a built-in track")
        if not track.verifier_path or not track.verifier_path.is_file():
            return {
                "track_id": track.track_id,
                "has_verifier": False,
                "passed": False,
                "returncode": -1,
                "stdout": "",
                "stderr": "No verify.py or solve.sh found in track directory.",
            }
        safe_env = {
            "PATH": _os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": str(track.root_dir),
            "PYTHONDONTWRITEBYTECODE": "1",
            "POLYCTF_TRACK_DIR": str(track.root_dir),
        }
        if _os.name == "nt":
            for win_key in ("SYSTEMROOT", "WINDIR", "TEMP", "TMP"):
                win_val = _os.environ.get(win_key)
                if win_val:
                    safe_env[win_key] = win_val
        if track.verifier_path.suffix == ".py":
            cmd = [_sys.executable, "-B", str(track.verifier_path)]
        else:
            cmd = ["sh", str(track.verifier_path)]
        proc = subprocess.run(
            cmd,
            cwd=str(track.root_dir),
            env=safe_env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return {
            "track_id": track.track_id,
            "has_verifier": True,
            "verifier": track.verifier_path.name,
            "passed": proc.returncode == 0,
            "returncode": proc.returncode,
            "stdout": proc.stdout[-4000:],
            "stderr": proc.stderr[-4000:],
        }

    def import_track(self, source: str) -> TrackSpec:
        """Safely import a Track Pack and register it in SQLite state."""
        spec = import_track_pack(source, self.user_tracks_dir)
        self.store.register_imported_track(spec.track_id, source, spec.root_dir)
        return spec

    def state_snapshot(self) -> dict[str, Any]:
        """Reconcile stale PIDs and return current score, solves, instances, and AttackBox state."""
        self.store.reconcile_stale_pids()
        return {
            "score": self.store.total_score(),
            "solves": self.store.get_solves(),
            "instances": self.store.list_instances(role="target"),
            "attackbox": self.store.get_attackbox_instance(),
        }

    @staticmethod
    def _load_challenge_static_flag(track: TrackSpec) -> str | None:
        """Read DEFAULT_RECEIPT from a challenge track app.py without executing it."""
        import ast as _ast

        if track.mode != "challenge":
            return None
        app_path = track.root_dir / "app.py"
        if not app_path.is_file():
            return None
        try:
            tree = _ast.parse(app_path.read_text(encoding="utf-8"))
        except (OSError, SyntaxError):
            return None
        for node in tree.body:
            if isinstance(node, _ast.Assign):
                for target in node.targets:
                    if isinstance(target, _ast.Name) and target.id == "DEFAULT_RECEIPT":
                        if isinstance(node.value, _ast.Constant) and isinstance(node.value.value, str):
                            return node.value.value.strip()
        return None

    def submit_flag(self, track_id: str, os_id: str, level: int, flag: str) -> dict[str, Any]:
        """Verify a submitted flag in constant time and record points if valid."""
        import hmac as _hmac

        track = self.get_track(track_id)
        clean_os = normalize_os_id(validate_identifier(os_id, "os_id"))
        if clean_os not in track.supported_oses:
            raise PolyCTFSecurityError(f"OS {clean_os!r} is not supported by track {track.track_id!r}")
        lvl_spec = track.get_level(validate_level(level))
        ok = verify_flag(flag, track.track_id, clean_os, lvl_spec.number, self.secret, prefix=track.flag_prefix)
        if not ok and clean_os == "debian":
            ok = verify_flag(
                flag, track.track_id, "debian64", lvl_spec.number, self.secret, prefix=track.flag_prefix
            )
        if not ok:
            static_flag = self._load_challenge_static_flag(track)
            if static_flag and _hmac.compare_digest(flag.strip(), static_flag):
                ok = True
        already_solved = False
        if ok:
            created = self.store.record_solve(
                track.track_id,
                clean_os,
                lvl_spec.number,
                lvl_spec.points,
                runtime=track.runtime,
                section=track.section,
            )
            already_solved = not created
        return {
            "valid": ok,
            "already_solved": already_solved,
            "points": lvl_spec.points if ok else 0,
            "total_score": self.store.total_score(),
            "writeup_unlocked": bool(ok and track.writeup_path and track.writeup_path.is_file()),
        }

    def up_vm(
        self,
        track_id: str,
        os_id: str,
        dry_run: bool = False,
        ram_mb: int = 1024,
        cpus: int = 2,
        runtime: str | None = None,
        allow_system_containers: bool = False,
    ) -> dict[str, Any]:
        """Prepare artifacts and launch or dry-run a track VM (host native driver) or system container."""
        track = self.get_track(track_id)
        clean_os = normalize_os_id(validate_identifier(os_id, "os_id"))
        raw_runtime = (runtime or "").strip().lower()
        clean_runtime = (
            default_vm_runtime()
            if raw_runtime in ("", "any", "vm")
            else validate_identifier(raw_runtime, "runtime")
        )
        if clean_os not in track.supported_oses:
            raise PolyCTFSecurityError(f"OS {clean_os!r} not supported by {track.track_id}")
        plat = sys.platform.lower()
        if clean_runtime == "qemu" and plat.startswith("freebsd"):
            raise PolyCTFSecurityError("QEMU não é suportado como driver de VM no FreeBSD; use bhyve.")
        if clean_runtime == "qemu" and plat.startswith("openbsd"):
            raise PolyCTFSecurityError("QEMU não é suportado como driver de VM no OpenBSD; use vmm.")
        if clean_runtime not in ("qemu", "bhyve", "vmm"):
            return self._up_container(
                track=track,
                os_id=clean_os,
                runtime=clean_runtime,
                dry_run=dry_run,
                allow_system_containers=allow_system_containers,
            )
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
            prefix=track.flag_prefix,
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
        vm_name = f"polyctf-{track.track_id}-{clean_os}"
        if clean_runtime == "bhyve":
            cmd = build_bhyve_cmd(launch_spec, dry_run=dry_run)
            serial_sock = f"/dev/nmdm-{vm_name}-B"
            monitor_sock = ""
            console_command = f"cu -l {serial_sock}"
            vm_bin = "bhyve"
        elif clean_runtime == "vmm":
            cmd = build_vmm_cmd(launch_spec)
            serial_sock = ""
            monitor_sock = ""
            console_command = f"vmctl console {vm_name}"
            vm_bin = "vmctl"
        else:
            cmd = build_qemu_cmd(launch_spec, dry_run=dry_run)
            if _is_windows():
                serial_sock = _extract_tcp_endpoint(cmd, "-serial")
                monitor_sock = _extract_tcp_endpoint(cmd, "-monitor")
                console_command = f"tcp://{serial_sock}"
            else:
                serial_sock = str(resolve_unix_socket_path(inst_dir, vm_name, "serial"))
                monitor_sock = str(resolve_unix_socket_path(inst_dir, vm_name, "monitor"))
                console_command = f"socat -,raw,echo=0 UNIX-CONNECT:{serial_sock}"
            vm_bin = launch_spec.qemu_binary
        null_hosts = "NUL" if _is_windows() else "/dev/null"
        ssh_command = f"ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile={null_hosts} -p {ports[22]} {img_spec.default_user}@127.0.0.1"

        pid: int | None = None
        status = "dry-run"
        if not dry_run:
            base_img = base_image_path(self.images_dir, clean_os)
            create_cow_overlay(base_img, overlay)
            if not shutil.which(vm_bin):
                raise FileNotFoundError(f"Missing hypervisor binary: {vm_bin}")
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            pid = proc.pid
            status = "running"

        record = {
            "track_id": track.track_id,
            "os_id": clean_os,
            "role": "target",
            "runtime": clean_runtime,
            "host_os": detect_container_host(),
            "pid": pid,
            "status": status,
            "overlay_path": str(overlay),
            "seed_path": str(seed),
            "ports": {str(k): v for k, v in ports.items()},
            "serial_sock": serial_sock,
            "monitor_sock": monitor_sock,
            "ssh_command": ssh_command,
            "console_command": console_command,
        }
        self.store.upsert_instance(record)
        return {
            **record,
            "iso_backend": iso_backend,
            "qemu_cmd": cmd,
            "serial_bootstrap": render_serial_bootstrap(track.dynamic_flag_dir, flag_files)
            if img_spec.cloudinit_impl == "serial-bootstrap"
            else None,
        }

    def _up_container(
        self,
        track: TrackSpec,
        os_id: str,
        runtime: str,
        dry_run: bool,
        allow_system_containers: bool,
    ) -> dict[str, Any]:
        host_os = detect_container_host()
        if runtime in ("", "any", "vm"):
            raise PolyCTFSecurityError(f"Unsupported system container runtime: {runtime!r}")
        if not dry_run and not allow_system_containers:
            raise PolyCTFSecurityError(
                "System containers require explicit opt-in (allow_system_containers=true) or dry_run=true."
            )
        guest_ports = sorted({22, *(lvl.port for lvl in track.levels)})
        ports = allocate_loopback_ports(guest_ports)
        inst_dir = self.instances_dir / track.track_id / f"{runtime}-{os_id}"
        inst_dir.mkdir(parents=True, exist_ok=True)
        c_name = f"polyctf-{track.track_id}-{os_id}"
        net_name = ensure_incus_network("polyctf-net") if (runtime == "incus" and not dry_run) else "polyctf-net"
        c_spec = ContainerLaunchSpec(
            name=c_name,
            track_id=track.track_id,
            os_id=os_id,
            runtime=runtime,
            host_os=host_os,
            port_forwards=ports,
            network_name=net_name,
        )
        cmd = build_container_cmd(c_spec, allow_system_containers=(allow_system_containers or dry_run))
        if runtime == "incus" and not dry_run:
            cmd = [resolve_incus_image(os_id) if part == f"images:{os_id}" else part for part in cmd]
        status = "dry-run"
        pid: int | None = None
        if not dry_run:
            if not shutil.which(cmd[0]):
                raise FileNotFoundError(f"Missing container runtime binary: {cmd[0]}")
            run_container_cmd(cmd)
            status = "running"
        null_hosts = "NUL" if _is_windows() else "/dev/null"
        ssh_command = f"ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile={null_hosts} -p {ports[22]} root@127.0.0.1"
        console_command = " ".join(cmd)
        record = {
            "track_id": track.track_id,
            "os_id": os_id,
            "role": "target",
            "runtime": runtime,
            "host_os": host_os,
            "pid": pid,
            "status": status,
            "overlay_path": "",
            "seed_path": "",
            "ports": {str(k): v for k, v in ports.items()},
            "serial_sock": "",
            "monitor_sock": "",
            "ssh_command": ssh_command,
            "console_command": console_command,
        }
        self.store.upsert_instance(record)
        return {**record, "container_cmd": cmd}

    def down_vm(self, track_id: str, os_id: str, runtime: str | None = None) -> dict[str, Any]:
        """Stop a running VM or container instance cleanly and update its SQLite status."""
        clean_track = validate_identifier(track_id, "track_id")
        clean_os = normalize_os_id(validate_identifier(os_id, "os_id"))
        existing = self.store.get_instance(clean_track, clean_os, role="target", runtime=runtime)
        stopped = False
        if existing:
            inst_runtime = str(existing.get("runtime", "qemu"))
            if inst_runtime in ("qemu", "bhyve", "vmm"):
                stopped = stop_vm_pid(existing.get("pid"))
            else:
                stop_cmd = stop_container_cmd(inst_runtime, f"polyctf-{clean_track}-{clean_os}")
                if stop_cmd and shutil.which(stop_cmd[0]):
                    subprocess.run(stop_cmd, check=False, capture_output=True, text=True)
                    stopped = True
            existing["pid"] = None
            existing["status"] = "stopped"
            self.store.upsert_instance(existing)
        return {"track_id": clean_track, "os_id": clean_os, "stopped": stopped}

    def reset_vm(
        self,
        track_id: str,
        os_id: str,
        dry_run: bool = False,
        runtime: str | None = None,
        allow_system_containers: bool = False,
    ) -> dict[str, Any]:
        """Stop an instance, discard its CoW overlay and seed ISO, and recreate cleanly."""
        self.down_vm(track_id, os_id, runtime=runtime)
        clean_track = validate_identifier(track_id, "track_id")
        clean_os = normalize_os_id(validate_identifier(os_id, "os_id"))
        inst_dir = self.instances_dir / clean_track / clean_os
        for artifact in ("overlay.qcow2", "seed.iso"):
            path = inst_dir / artifact
            if path.exists():
                path.unlink()
        return self.up_vm(
            clean_track,
            clean_os,
            dry_run=dry_run,
            runtime=runtime,
            allow_system_containers=allow_system_containers,
        )

    def attackbox_status(self) -> dict[str, Any]:
        """Reconcile PIDs and return current AttackBox instance state."""
        self.store.reconcile_stale_pids()
        inst = self.store.get_attackbox_instance()
        host_os = detect_container_host()
        def_mode, def_os = default_attackbox_plan(host_os)
        return {
            "active": bool(inst and inst.get("status") == "running"),
            "host_os": host_os,
            "default_mode": def_mode,
            "default_os": def_os,
            "instance": inst,
        }

    def attackbox_up(
        self,
        os_id: str,
        mode: str = "vm",
        dry_run: bool = False,
        ram_mb: int = 1024,
        cpus: int = 2,
        allow_system_containers: bool = False,
    ) -> dict[str, Any]:
        """Plan and start or dry-run an isolated AttackBox in VM or container mode."""
        clean_os = normalize_os_id(validate_identifier(os_id, "os_id"))
        clean_mode = mode.strip().lower()
        if clean_mode not in ("vm", "container"):
            raise PolyCTFSecurityError(f"Invalid AttackBox mode: {mode!r}")
        host_os = detect_container_host()
        if clean_mode == "container" and not dry_run and not allow_system_containers:
            raise PolyCTFSecurityError(
                "AttackBox container mode requires explicit opt-in (allow_system_containers=true) or dry_run=true."
            )
        ports = allocate_loopback_ports([22])
        ssh_port = ports[22]
        ab_dir = self.instances_dir / "attackbox" / f"{clean_mode}-{clean_os}"
        ab_dir.mkdir(parents=True, exist_ok=True)
        plan = build_attackbox_plan(
            clean_os,
            clean_mode,
            host_os,
            allow_system_containers=(allow_system_containers or dry_run),
        )
        runtime = str(plan.get("runtime", "qemu" if clean_mode == "vm" else "incus"))
        instance_name = f"polyctf-attackbox-{clean_os}"
        ssh_cmd, console_cmd = format_attackbox_commands(
            ssh_port, clean_os, clean_mode, runtime, instance_name
        )
        commands = {"ssh_command": ssh_cmd, "console_command": console_cmd}
        userdata = str(plan.get("userdata", render_attackbox_userdata(clean_os)))
        if clean_mode == "container":
            net_name = ensure_incus_network("polyctf-net") if (runtime == "incus" and not dry_run) else "polyctf-net"
            ct_spec = ContainerLaunchSpec(
                name=instance_name,
                track_id="attackbox",
                os_id=clean_os,
                runtime=runtime,
                host_os=host_os,
                port_forwards={22: ssh_port},
                network_name=net_name,
            )
            cmd = build_container_cmd(ct_spec, allow_system_containers=True)
            if runtime == "incus" and not dry_run:
                cmd = [resolve_incus_image(clean_os) if part == f"images:{clean_os}" else part for part in cmd]
        else:
            accel, _ = detect_host_accel()
            img_spec = get_image_spec(clean_os)
            vm_spec = VmLaunchSpec(
                track_id="attackbox",
                os_id=clean_os,
                overlay_path=ab_dir / "overlay.qcow2",
                seed_path=ab_dir / "seed.iso",
                runtime_dir=ab_dir,
                port_forwards={22: ssh_port},
                ram_mb=ram_mb,
                cpus=cpus,
                uefi_required=img_spec.uefi_required,
                accel=accel,
                arena_socket=ab_dir / "arena.sock",
                arena_role="client",
                arena_mode="unix",
            )
            if runtime == "bhyve":
                cmd = build_bhyve_cmd(vm_spec, dry_run=dry_run)
            elif runtime == "vmm":
                cmd = build_vmm_cmd(vm_spec)
            else:
                cmd = build_qemu_cmd(vm_spec, dry_run=dry_run)
        pid: int | None = None
        status = "dry-run"
        if not dry_run and cmd:
            if not shutil.which(cmd[0]):
                raise FileNotFoundError(f"Missing binary for AttackBox: {cmd[0]}")
            if clean_mode == "vm":
                proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                pid = proc.pid
            else:
                run_container_cmd(cmd)
            status = "running"

        record = {
            "track_id": "attackbox",
            "os_id": clean_os,
            "role": "attackbox",
            "runtime": runtime,
            "host_os": host_os,
            "pid": pid,
            "status": status,
            "overlay_path": str(plan.get("overlay_path", "")),
            "seed_path": str(plan.get("seed_path", "")),
            "ports": {"22": ssh_port},
            "serial_sock": str(plan.get("serial_sock", "")),
            "monitor_sock": str(plan.get("monitor_sock", "")),
            "ssh_command": str(commands.get("ssh_command", f"ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile={('NUL' if _is_windows() else '/dev/null')} -p {ssh_port} {clean_os}@127.0.0.1")),
            "console_command": str(commands.get("console_command", "")),
        }
        if not dry_run:
            self.store.upsert_instance(record)
        return {
            **record,
            "plan": plan,
            "commands": commands,
            "userdata_preview": userdata,
        }

    def attackbox_down(self) -> dict[str, Any]:
        """Stop the active AttackBox instance if present."""
        existing = self.store.get_attackbox_instance()
        stopped = False
        if existing:
            inst_runtime = str(existing.get("runtime", "qemu"))
            if inst_runtime in ("qemu", "bhyve", "vmm"):
                stopped = stop_vm_pid(existing.get("pid"))
            else:
                stop_cmd = stop_container_cmd(inst_runtime, f"polyctf-attackbox-{existing['os_id']}")
                if stop_cmd and shutil.which(stop_cmd[0]):
                    subprocess.run(stop_cmd, check=False, capture_output=True, text=True)
                    stopped = True
            existing["pid"] = None
            existing["status"] = "stopped"
            self.store.upsert_instance(existing)
        return {"stopped": stopped, "instance": existing}

    @staticmethod
    def _load_provision_script(track: TrackSpec, os_id: str) -> str:
        clean_os = normalize_os_id(os_id)
        candidates = (
            f"provision_{clean_os}.sh",
            "provision_debian.sh" if clean_os == "debian" else "",
        )
        for script_name in candidates:
            if not script_name:
                continue
            for folder in ("level2_host", "provision"):
                candidate = track.root_dir / folder / script_name
                if candidate.is_file():
                    return candidate.read_text(encoding="utf-8")
        return ""
