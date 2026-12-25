"""Cross-platform QEMU hypervisor probing, isolated command builder, and VM lifecycle."""

from __future__ import annotations

import hashlib
import os
import platform
import shutil
import signal
import socket
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from polyctf._compat import copy_file
from polyctf.core.catalog import CONTAINER_PROFILES, normalize_os_id
from polyctf.core.cloudinit import detect_iso_tool
from polyctf.core.containers import detect_container_host, probe_container_runtimes
from polyctf.core.security import (
    PolyCTFSecurityError,
    ensure_loopback_host,
    escape_qemu_opt,
    validate_identifier,
    validate_port,
)

OVMF_CANDIDATES = (
    Path("/usr/share/OVMF/OVMF_CODE.fd"),
    Path("/usr/share/edk2/ovmf/OVMF_CODE.fd"),
    Path("/usr/local/share/uefi-firmware/BHYVE_UEFI.fd"),
    Path("/usr/local/share/qemu/edk2-x86_64-code.fd"),
    Path("/opt/homebrew/share/qemu/edk2-x86_64-code.fd"),
)

OVMF_VARS_CANDIDATES = (
    Path("/usr/share/OVMF/OVMF_VARS.fd"),
    Path("/usr/share/edk2/ovmf/OVMF_VARS.fd"),
    Path("/usr/local/share/qemu/edk2-i386-vars.fd"),
)


def detect_qemu_binary(arch: str | None = None) -> str:
    """Select the QEMU system binary matching the host CPU architecture."""
    raw = (arch if arch is not None else platform.machine()).strip().lower()
    if raw in ("aarch64", "arm64"):
        return "qemu-system-aarch64"
    if raw in ("riscv64", "rv64"):
        return "qemu-system-riscv64"
    if raw in ("x86_64", "amd64", "x64"):
        return "qemu-system-x86_64"
    return "qemu-system-x86_64"


@dataclass(frozen=True)
class VmLaunchSpec:
    """Deterministic launch specification for an isolated PolyCTF QEMU guest."""

    track_id: str
    os_id: str
    overlay_path: Path
    seed_path: Path
    runtime_dir: Path
    port_forwards: dict[int, int] = field(default_factory=dict)
    ram_mb: int = 1024
    cpus: int = 2
    uefi_required: bool = False
    accel: str = "tcg"
    qemu_binary: str = field(default_factory=detect_qemu_binary)
    arena_socket: Path | None = None
    arena_port: int | None = None
    arena_role: str = ""
    arena_mode: str = "unix"


def _is_windows() -> bool:
    """Return True when running on Windows."""
    return os.name == "nt"


def _escape_qemu_opt(value: str) -> str:
    return escape_qemu_opt(value)


def _validate_unix_sock_path(path: Path) -> str:
    raw = str(path)
    if len(raw.encode("utf-8")) >= 100:
        raise PolyCTFSecurityError(
            f"Unix socket path exceeds safe sun_path limit (<100 bytes): {raw!r}"
        )
    return _escape_qemu_opt(raw)


def ensure_unix_socket_dir(sock_path: Path) -> None:
    """Create the parent directory of a Unix socket with owner-only (0700) permissions."""
    parent = Path(sock_path).parent
    try:
        parent.mkdir(parents=True, exist_ok=True)
        os.chmod(parent, 0o700)
    except OSError:
        pass


def resolve_unix_socket_path(runtime_dir: Path, vm_name: str, kind: str) -> Path:
    """Build a short Unix socket path (<100 bytes) under XDG_RUNTIME_DIR or /tmp."""
    digest = hashlib.sha256(f"{runtime_dir}:{vm_name}:{kind}".encode("utf-8")).hexdigest()[:12]
    xdg_rt = os.environ.get("XDG_RUNTIME_DIR", "").strip()
    if xdg_rt:
        candidate = Path(xdg_rt) / "polyctf" / f"{digest}.sock"
        if len(str(candidate).encode("utf-8")) < 100:
            return candidate
    uid = os.getuid() if hasattr(os, "getuid") else 0
    return Path(f"/tmp/polyctf-{uid}") / f"{digest}.sock"


def _probe_qemu_accels(qemu_bin: str) -> set[str]:
    if not shutil.which(qemu_bin):
        return set()
    try:
        res = subprocess.run(
            [qemu_bin, "-accel", "help"],
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
        return {line.strip().lower() for line in res.stdout.splitlines() if line.strip()}
    except (OSError, subprocess.TimeoutExpired):
        return set()


def detect_host_accel(qemu_bin: str | None = None) -> tuple[str, str]:
    """Detect the best unprivileged QEMU accelerator and CPU model for the host."""
    resolved_bin = qemu_bin or detect_qemu_binary()
    supported = _probe_qemu_accels(resolved_bin)
    plat = sys.platform.lower()
    arch = platform.machine().lower()
    if plat.startswith("linux"):
        if "kvm" in supported and os.path.exists("/dev/kvm") and os.access("/dev/kvm", os.R_OK | os.W_OK):
            return ("kvm", "host")
    elif plat == "darwin":
        if "hvf" in supported and arch in ("x86_64", "amd64"):
            return ("hvf", "host")
    elif plat == "win32":
        override = (os.environ.get("POLYCTF_WIN_ACCEL") or os.environ.get("SHELL_WIN_VM_BACKEND") or "").strip().lower()
        if override == "tcg":
            return ("tcg", "max")
        if override == "whpx" or "whpx" in supported:
            return ("whpx,kernel-irqchip=off", "max")
    elif plat.startswith("netbsd"):
        if "nvmm" in supported and os.path.exists("/dev/nvmm") and os.access("/dev/nvmm", os.R_OK | os.W_OK):
            return ("nvmm", "host")
    return ("tcg", "max")


def locate_ovmf() -> Path | None:
    """Locate an installed UEFI OVMF firmware code file if available on the host."""
    for candidate in OVMF_CANDIDATES:
        if candidate.is_file():
            return candidate
    return None


def locate_ovmf_vars() -> Path | None:
    """Locate an installed UEFI OVMF variables template file if available."""
    for candidate in OVMF_VARS_CANDIDATES:
        if candidate.is_file():
            return candidate
    return None


def _probe_windows_virtualization(qemu_bin: str | None = None) -> dict[str, bool]:
    """Probe Hyper-V, WHPX (Windows Home/Pro), WSL2, VirtualBox, and VMware without Admin."""
    sys32 = Path(os.environ.get("WINDIR", r"C:\Windows")) / "System32"
    hyperv_installed = (sys32 / "vmms.exe").is_file()
    whpx_dll_present = (sys32 / "WinHvPlatform.dll").is_file()
    whpx_qemu_compiled = "whpx" in _probe_qemu_accels(qemu_bin or detect_qemu_binary())
    wsl_available = bool(shutil.which("wsl"))
    vbox_available = bool(shutil.which("VBoxManage")) or (
        Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
        / "Oracle"
        / "VirtualBox"
        / "VBoxManage.exe"
    ).is_file()
    vmware_available = bool(shutil.which("vmrun"))
    hyperv_admin_group = False
    if shutil.which("whoami"):
        try:
            res = subprocess.run(
                ["whoami", "/groups"],
                check=False,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=5,
            )
            hyperv_admin_group = "S-1-5-32-578" in res.stdout
        except (OSError, subprocess.TimeoutExpired):
            hyperv_admin_group = False
    return {
        "hyperv_installed": hyperv_installed,
        "hyperv_admin_group": hyperv_admin_group,
        "whpx_dll_present": whpx_dll_present,
        "whpx_qemu_compiled": whpx_qemu_compiled,
        "wsl_available": wsl_available,
        "vbox_available": vbox_available,
        "vmware_available": vmware_available,
    }


def doctor() -> dict[str, Any]:
    """Run a non-destructive host capability, hypervisor, and container runtime check."""
    qemu_name = detect_qemu_binary()
    qemu_bin = shutil.which(qemu_name)
    qemu_x86_64 = shutil.which("qemu-system-x86_64")
    qemu_img = shutil.which("qemu-img")
    git_bin = shutil.which("git")
    iso_tool = detect_iso_tool()
    accel, cpu_model = detect_host_accel(qemu_name)
    ovmf = locate_ovmf()
    host_os = detect_container_host()
    runtimes = dict(probe_container_runtimes())
    raw_profile = CONTAINER_PROFILES.get(host_os)
    container_profile = (
        {**raw_profile, "oses": list(raw_profile["oses"])} if raw_profile else None
    )
    notes: list[str] = []
    windows_virt: dict[str, bool] | None = None
    if sys.platform == "win32":
        windows_virt = _probe_windows_virtualization(qemu_name)
        runtimes["wsl"] = windows_virt["wsl_available"]
        runtimes["hyperv"] = windows_virt["hyperv_installed"]
        runtimes["whpx"] = windows_virt["whpx_dll_present"]
        runtimes["virtualbox"] = windows_virt["vbox_available"]
        if windows_virt["hyperv_installed"] and not windows_virt["hyperv_admin_group"]:
            notes.append(
                "Hyper-V detected; add user to Hyper-V Administrators (S-1-5-32-578) for unprivileged use."
            )
        elif windows_virt["hyperv_installed"] and windows_virt["hyperv_admin_group"]:
            notes.append("Hyper-V ready without elevation (member of S-1-5-32-578).")
        elif windows_virt["whpx_dll_present"]:
            notes.append(
                "Windows Home/Pro: Hyper-V completo ausente; QEMU+WHPX disponível via WinHvPlatform.dll."
            )
        else:
            notes.append(
                "Ative o recurso Windows Hypervisor Platform (HypervisorPlatform) para acelerar QEMU no Windows Home/Pro."
            )
    if sys.platform.startswith("freebsd"):
        for tool in ("bhyve", "bastille", "lxc", "fbc"):
            runtimes[tool] = bool(shutil.which(tool))
        if runtimes["bhyve"]:
            notes.append("Native bhyve detected; VM track defaults to unprivileged QEMU user-mode.")
    if sys.platform.startswith("openbsd") and shutil.which("vmctl"):
        notes.append("Native vmm/vmctl detected; VM track defaults to unprivileged QEMU user-mode.")
    return {
        "python": platform.python_version(),
        "platform": sys.platform,
        "host_os": host_os,
        "arch": platform.machine(),
        "qemu_binary": qemu_name,
        "qemu_system_x86_64": bool(qemu_x86_64 or qemu_bin),
        "qemu_img": bool(qemu_img),
        "git": bool(git_bin),
        "iso_builder": iso_tool or "python-iso9660",
        "accel": accel,
        "cpu_model": cpu_model,
        "ovmf_path": str(ovmf) if ovmf else None,
        "runtimes": runtimes,
        "container_profile": container_profile,
        "windows_virtualization": windows_virt,
        "ready": bool(qemu_bin and qemu_img),
        "notes": notes,
    }


def allocate_loopback_ports(guest_ports: list[int]) -> dict[int, int]:
    """Allocate free ephemeral 127.0.0.1 host ports for each requested guest port."""
    allocated: dict[int, int] = {}
    sockets: list[socket.socket] = []
    try:
        for guest_port in guest_ports:
            clean_guest = validate_port(guest_port, "guest_port")
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.bind(("127.0.0.1", 0))
            host_port = int(sock.getsockname()[1])
            sockets.append(sock)
            allocated[clean_guest] = host_port
    finally:
        for sock in sockets:
            sock.close()
    return allocated


def deterministic_mac(track_id: str, os_id: str, nic_index: int = 0) -> str:
    """Derive a deterministic locally administered unicast MAC address."""
    seed = f"{track_id}:{os_id}:{nic_index}".encode("utf-8")
    digest = hashlib.sha256(seed).digest()
    return "52:54:00:{:02x}:{:02x}:{:02x}".format(digest[0], digest[1], digest[2])


def _append_arena_netdev(cmd: list[str], spec: VmLaunchSpec, track: str, os_id: str) -> None:
    role = spec.arena_role.strip().lower()
    if not role and spec.arena_socket is None and spec.arena_port is None:
        return
    is_server = role in ("target", "server", "listen")
    mode = spec.arena_mode.strip().lower()
    if mode == "unix" and spec.arena_socket is not None:
        if _is_windows():
            arena_port = spec.arena_port or allocate_loopback_ports([1])[1]
            port = validate_port(arena_port, "arena_port")
            endpoint = f"listen=127.0.0.1:{port}" if is_server else f"connect=127.0.0.1:{port}"
            cmd.extend(
                [
                    "-netdev",
                    f"socket,id=net1,{endpoint}",
                    "-device",
                    f"virtio-net-pci,netdev=net1,mac={deterministic_mac(track, os_id, 1)}",
                ]
            )
            return
        sock_path = _validate_unix_sock_path(spec.arena_socket)
        server_flag = "on" if is_server else "off"
        cmd.extend(
            [
                "-netdev",
                f"stream,id=net1,server={server_flag},addr.type=unix,addr.path={sock_path}",
                "-device",
                f"virtio-net-pci,netdev=net1,mac={deterministic_mac(track, os_id, 1)}",
            ]
        )
        return
    if mode in ("tcp", "socket") and spec.arena_port is not None:
        port = validate_port(spec.arena_port, "arena_port")
        endpoint = f"listen=127.0.0.1:{port}" if is_server else f"connect=127.0.0.1:{port}"
        cmd.extend(
            [
                "-netdev",
                f"socket,id=net1,{endpoint}",
                "-device",
                f"virtio-net-pci,netdev=net1,mac={deterministic_mac(track, os_id, 1)}",
            ]
        )
        return
    if mode == "mcast":
        raise PolyCTFSecurityError("Multicast QEMU networking is forbidden for cross-platform safety")


def build_qemu_cmd(
    spec: VmLaunchSpec,
    bind_host: str = "127.0.0.1",
    dry_run: bool = False,
) -> list[str]:
    """Build a strict, unprivileged, loopback-only QEMU command line."""
    host = ensure_loopback_host(bind_host)
    track = validate_identifier(spec.track_id, "track_id")
    os_id = normalize_os_id(spec.os_id)
    ram = max(256, min(int(spec.ram_mb), 16384))
    cpus = max(1, min(int(spec.cpus), 16))
    cpu_model = "host" if spec.accel in ("kvm", "hvf", "nvmm") else "max"
    vm_name = f"polyctf-{track}-{os_id}"

    netdev_parts = ["user", "id=net0", "restrict=on"]
    for guest_port, host_port in sorted(spec.port_forwards.items()):
        g_port = validate_port(guest_port, "guest_port")
        h_port = validate_port(host_port, "host_port")
        netdev_parts.append(f"hostfwd=tcp:{host}:{h_port}-:{g_port}")

    if _is_windows():
        ctrl_ports = allocate_loopback_ports([1, 2])
        serial_arg = f"tcp:127.0.0.1:{ctrl_ports[1]},server=on,wait=off"
        monitor_arg = f"tcp:127.0.0.1:{ctrl_ports[2]},server=on,wait=off"
    else:
        serial_path = resolve_unix_socket_path(spec.runtime_dir, vm_name, "serial")
        monitor_path = resolve_unix_socket_path(spec.runtime_dir, vm_name, "monitor")
        serial_sock = _validate_unix_sock_path(serial_path)
        monitor_sock = _validate_unix_sock_path(monitor_path)
        if not dry_run:
            ensure_unix_socket_dir(serial_path)
            ensure_unix_socket_dir(monitor_path)
        serial_arg = f"unix:{serial_sock},server,nowait"
        monitor_arg = f"unix:{monitor_sock},server,nowait"
    pid_file = str(spec.runtime_dir / f"{vm_name}.pid")
    overlay_arg = _escape_qemu_opt(str(spec.overlay_path))
    seed_arg = _escape_qemu_opt(str(spec.seed_path))

    cmd = [
        spec.qemu_binary,
        "-name",
        vm_name,
        "-machine",
        "q35",
        "-accel",
        spec.accel,
        "-cpu",
        cpu_model,
        "-m",
        str(ram),
        "-smp",
        str(cpus),
        "-nographic",
        "-display",
        "none",
        "-serial",
        serial_arg,
        "-monitor",
        monitor_arg,
        "-pidfile",
        pid_file,
        "-drive",
        f"file={overlay_arg},if=virtio,format=qcow2,cache=writeback,discard=unmap",
        "-drive",
        f"file={seed_arg},if=virtio,media=disk,format=raw,readonly=on",
        "-netdev",
        ",".join(netdev_parts),
        "-device",
        f"virtio-net-pci,netdev=net0,mac={deterministic_mac(track, os_id, 0)}",
    ]
    _append_arena_netdev(cmd, spec, track, os_id)
    if spec.uefi_required:
        ovmf = locate_ovmf()
        if not ovmf:
            if not dry_run:
                raise FileNotFoundError(
                    f"UEFI firmware (OVMF_CODE.fd) is required for {os_id} but not found"
                )
        else:
            cmd.extend(["-drive", f"if=pflash,format=raw,readonly=on,file={_escape_qemu_opt(str(ovmf))}"])
            ovmf_vars = locate_ovmf_vars()
            if ovmf_vars:
                vars_copy = spec.runtime_dir / f"{vm_name}.ovmf_vars.fd"
                if not dry_run and not vars_copy.exists():
                    spec.runtime_dir.mkdir(parents=True, exist_ok=True)
                    copy_file(ovmf_vars, vars_copy)
                cmd.extend(["-drive", f"if=pflash,format=raw,file={_escape_qemu_opt(str(vars_copy))}"])
    return cmd


def stop_vm_pid(pid: int | None, timeout: float = 3.0) -> bool:
    """Terminate a running VM process via SIGTERM with SIGKILL fallback after timeout."""
    if pid is None or pid <= 0:
        return False
    try:
        os.kill(pid, signal.SIGTERM)
    except OSError:
        return False
    deadline = time.monotonic() + max(0.0, timeout)
    while time.monotonic() < deadline:
        try:
            os.kill(pid, 0)
        except OSError:
            return True
        time.sleep(0.05)
    sigkill = getattr(signal, "SIGKILL", signal.SIGTERM)
    try:
        os.kill(pid, sigkill)
    except OSError:
        return True
    return True
