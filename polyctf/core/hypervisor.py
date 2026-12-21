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
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from polyctf.core.cloudinit import detect_iso_tool
from polyctf.core.security import ensure_loopback_host, validate_identifier, validate_port

OVMF_CANDIDATES = (
    Path("/usr/share/OVMF/OVMF_CODE.fd"),
    Path("/usr/share/edk2/ovmf/OVMF_CODE.fd"),
    Path("/usr/local/share/uefi-firmware/BHYVE_UEFI.fd"),
    Path("/usr/local/share/qemu/edk2-x86_64-code.fd"),
    Path("/opt/homebrew/share/qemu/edk2-x86_64-code.fd"),
)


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
    qemu_binary: str = "qemu-system-x86_64"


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
    except OSError:
        return set()


def detect_host_accel(qemu_bin: str = "qemu-system-x86_64") -> tuple[str, str]:
    """Detect the best unprivileged QEMU accelerator and CPU model for the host."""
    supported = _probe_qemu_accels(qemu_bin)
    plat = sys.platform.lower()
    arch = platform.machine().lower()
    if plat.startswith("linux"):
        if "kvm" in supported and os.path.exists("/dev/kvm") and os.access("/dev/kvm", os.R_OK | os.W_OK):
            return ("kvm", "host")
    elif plat == "darwin":
        if "hvf" in supported and arch in ("x86_64", "amd64"):
            return ("hvf", "host")
    elif plat == "win32":
        if "whpx" in supported:
            return ("whpx,kernel-irqchip=off", "max")
    elif plat.startswith("netbsd"):
        if "nvmm" in supported and os.path.exists("/dev/nvmm") and os.access("/dev/nvmm", os.R_OK | os.W_OK):
            return ("nvmm", "host")
    return ("tcg", "max")


def locate_ovmf() -> Path | None:
    """Locate an installed UEFI OVMF firmware file if available on the host."""
    for candidate in OVMF_CANDIDATES:
        if candidate.is_file():
            return candidate
    return None


def doctor() -> dict[str, Any]:
    """Run a non-destructive host capability and dependency check."""
    qemu_bin = shutil.which("qemu-system-x86_64")
    qemu_img = shutil.which("qemu-img")
    git_bin = shutil.which("git")
    iso_tool = detect_iso_tool()
    accel, cpu_model = detect_host_accel()
    ovmf = locate_ovmf()
    notes: list[str] = []
    if sys.platform.startswith("freebsd") and shutil.which("bhyve"):
        notes.append("Native bhyve detected; Phase 1 defaults to unprivileged QEMU user-mode.")
    if sys.platform.startswith("openbsd") and shutil.which("vmctl"):
        notes.append("Native vmm/vmctl detected; Phase 1 defaults to unprivileged QEMU user-mode.")
    return {
        "python": platform.python_version(),
        "platform": sys.platform,
        "arch": platform.machine(),
        "qemu_system_x86_64": bool(qemu_bin),
        "qemu_img": bool(qemu_img),
        "git": bool(git_bin),
        "iso_builder": iso_tool or "python-iso9660",
        "accel": accel,
        "cpu_model": cpu_model,
        "ovmf_path": str(ovmf) if ovmf else None,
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


def deterministic_mac(track_id: str, os_id: str) -> str:
    """Derive a deterministic locally administered unicast MAC address."""
    digest = hashlib.sha256(f"{track_id}:{os_id}".encode("utf-8")).digest()
    return "52:54:00:{:02x}:{:02x}:{:02x}".format(digest[0], digest[1], digest[2])


def build_qemu_cmd(spec: VmLaunchSpec, bind_host: str = "127.0.0.1") -> list[str]:
    """Build a strict, unprivileged, loopback-only QEMU command line."""
    host = ensure_loopback_host(bind_host)
    track = validate_identifier(spec.track_id, "track_id")
    os_id = validate_identifier(spec.os_id, "os_id")
    ram = max(256, min(int(spec.ram_mb), 16384))
    cpus = max(1, min(int(spec.cpus), 16))
    cpu_model = "host" if spec.accel in ("kvm", "hvf", "nvmm") else "max"
    vm_name = f"polyctf-{track}-{os_id}"

    netdev_parts = ["user", "id=net0", "restrict=on"]
    for guest_port, host_port in sorted(spec.port_forwards.items()):
        g_port = validate_port(guest_port, "guest_port")
        h_port = validate_port(host_port, "host_port")
        netdev_parts.append(f"hostfwd=tcp:{host}:{h_port}-:{g_port}")

    serial_sock = spec.runtime_dir / f"{vm_name}.serial.sock"
    monitor_sock = spec.runtime_dir / f"{vm_name}.monitor.sock"
    pid_file = spec.runtime_dir / f"{vm_name}.pid"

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
        f"unix:{serial_sock},server,nowait",
        "-monitor",
        f"unix:{monitor_sock},server,nowait",
        "-pidfile",
        str(pid_file),
        "-drive",
        f"file={spec.overlay_path},if=virtio,format=qcow2,cache=writeback,discard=unmap",
        "-drive",
        f"file={spec.seed_path},if=virtio,media=disk,format=raw,readonly=on",
        "-netdev",
        ",".join(netdev_parts),
        "-device",
        f"virtio-net-pci,netdev=net0,mac={deterministic_mac(track, os_id)}",
    ]
    if spec.uefi_required:
        ovmf = locate_ovmf()
        if ovmf:
            cmd.extend(["-drive", f"if=pflash,format=raw,readonly=on,file={ovmf}"])
    return cmd


def stop_vm_pid(pid: int | None) -> bool:
    """Terminate a running VM process cleanly via SIGTERM."""
    if pid is None or pid <= 0:
        return False
    try:
        os.kill(pid, signal.SIGTERM)
        return True
    except OSError:
        return False
