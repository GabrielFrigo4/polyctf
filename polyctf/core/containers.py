"""Unprivileged-safe system container runtime detection and command builders."""

from __future__ import annotations

import os
import platform
import posixpath
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from polyctf.core.catalog import CONTAINER_PROFILES, normalize_os_id
from polyctf.core.security import PolyCTFSecurityError, validate_identifier, validate_port


@dataclass(frozen=True)
class ContainerLaunchSpec:
    """Launch specification for an isolated PolyCTF system container instance."""

    name: str
    track_id: str
    os_id: str
    runtime: str
    host_os: str
    port_forwards: dict[int, int] = field(default_factory=dict)
    network_name: str = "polyctf-net"
    bind_mounts: tuple[str, ...] = ()


def detect_container_host() -> str:
    """Detect the canonical host operating system identifier for container selection."""
    plat = sys.platform.lower()
    if plat.startswith("linux"):
        return "linux"
    if plat.startswith("freebsd"):
        return "freebsd"
    if plat.startswith(("sunos", "illumos")):
        return "illumos"
    if plat == "darwin":
        return "darwin"
    if plat == "win32":
        return "windows"
    if plat.startswith("openbsd"):
        return "openbsd"
    if plat.startswith("netbsd"):
        return "netbsd"
    return "unknown"


@dataclass(frozen=True)
class HostSpec:
    """Canonical host virtualization and container specification."""

    vm_driver: str
    vm_runtime: str
    runtimes: tuple[str, ...]
    probe_bins: tuple[str, ...]
    support_tier: str


HOST_TIER_LABELS: dict[str, str] = {
    "class1_hardware": "Host Classe 1 (Hardware: Windows, Linux, FreeBSD)",
    "class2_vm_only": "Host Classe 2 (Uso em VM: macOS, OpenBSD, NetBSD, illumos)",
}

HOST_SPECS: dict[str, HostSpec] = {
    "linux": HostSpec(
        vm_driver="qemu-kvm",
        vm_runtime="qemu",
        runtimes=("kvm", "qemu-kvm", "incus", "podman", "docker"),
        probe_bins=("incus", "podman", "docker"),
        support_tier="class1_hardware",
    ),
    "freebsd": HostSpec(
        vm_driver="bhyve",
        vm_runtime="bhyve",
        runtimes=("bhyve", "linuxulator", "jail", "bastille", "ocijail", "podman", "dockerbox"),
        probe_bins=("bhyve", "bastille", "jail", "podman", "ocijail", "dockerbox"),
        support_tier="class1_hardware",
    ),
    "openbsd": HostSpec(
        vm_driver="vmm",
        vm_runtime="vmm",
        runtimes=("vmm",),
        probe_bins=("vmctl",),
        support_tier="class2_vm_only",
    ),
    "netbsd": HostSpec(
        vm_driver="qemu-nvmm",
        vm_runtime="qemu",
        runtimes=("nvmm", "qemu-nvmm"),
        probe_bins=(),
        support_tier="class2_vm_only",
    ),
    "illumos": HostSpec(
        vm_driver="bhyve",
        vm_runtime="bhyve",
        runtimes=("bhyve", "zoneadm", "zadm", "lx"),
        probe_bins=("bhyve", "zoneadm", "zadm"),
        support_tier="class2_vm_only",
    ),
    "windows": HostSpec(
        vm_driver="qemu-whpx",
        vm_runtime="qemu",
        runtimes=("whpx", "qemu-whpx", "hyperv", "wsl", "wslc", "podman", "docker"),
        probe_bins=("wsl", "wslc", "podman", "docker"),
        support_tier="class1_hardware",
    ),
    "darwin": HostSpec(
        vm_driver="qemu-hvf",
        vm_runtime="qemu",
        runtimes=("hvf", "qemu-hvf", "vfkit", "podman", "docker"),
        probe_bins=("podman", "docker", "vfkit"),
        support_tier="class2_vm_only",
    ),
}

HOST_RUNTIMES: dict[str, tuple[str, ...]] = {
    host: spec.runtimes for host, spec in HOST_SPECS.items()
}

ALL_HOST_RUNTIME_KEYS: tuple[str, ...] = tuple(
    dict.fromkeys(rt for spec in HOST_SPECS.values() for rt in spec.runtimes)
)

_PROBE_BINARIES: tuple[str, ...] = tuple(
    dict.fromkeys(bin_name for spec in HOST_SPECS.values() for bin_name in spec.probe_bins)
)


def _probe_freebsd_linuxulator() -> bool:
    if Path("/compat/linux").is_dir():
        return True
    if not shutil.which("kldstat"):
        return False
    try:
        res = subprocess.run(
            ["kldstat"],
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
        out = (res.stdout or "").lower()
        return any(mod in out for mod in ("linux64.ko", "linux.ko", "linux_common.ko"))
    except (OSError, subprocess.SubprocessError):
        return False


def probe_container_runtimes() -> dict[str, Any]:
    """Probe available native, OCI, and hardware-accelerated virtualization runtimes."""
    found: dict[str, Any] = {name: bool(shutil.which(name)) for name in _PROBE_BINARIES}
    found["hyperv"] = bool(shutil.which("vmms") or Path(os.environ.get("WINDIR", r"C:\Windows"), "System32", "vmms.exe").is_file())
    found["lx"] = Path("/usr/lib/brand/lx").is_dir()
    found["linuxulator"] = _probe_freebsd_linuxulator() if sys.platform.lower().startswith("freebsd") else False
    return found


def partition_runtimes_by_host(
    runtimes: dict[str, Any], host_os: str
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Split a probed runtime dict into (host_relevant, other_host_runtimes) preserving HOST_SPECS order."""
    host_order = HOST_RUNTIMES.get(host_os, ())
    allowed = set(host_order)
    host_map: dict[str, Any] = {name: runtimes[name] for name in host_order if name in runtimes}
    other_map: dict[str, Any] = {
        name: runtimes[name]
        for name in ALL_HOST_RUNTIME_KEYS
        if name not in allowed and name in runtimes
    }
    for name, avail in runtimes.items():
        if name in allowed:
            host_map.setdefault(name, avail)
        else:
            other_map.setdefault(name, avail)
    return host_map, other_map


def _normalize_mount_source(src_raw: str) -> str:
    """Normalize a POSIX or Windows bind-mount source path using posixpath."""
    cleaned = src_raw.strip().replace("\\", "/")
    if re.match(r"^[A-Za-z]:($|/)", cleaned):
        cleaned = cleaned[2:] or "/"
    return posixpath.normpath(cleaned)


_BLOCKED_SYSTEM_PREFIXES = ("/etc", "/proc", "/sys", "/dev", "/run", "/var/run", "/root/.ssh")
_BLOCKED_HOME_SUBPATHS = (
    ".ssh",
    ".gnupg",
    ".aws",
    ".docker",
    ".kube",
    ".config/incus",
    ".local/share/keyrings",
)


def _validate_bind_mount(mount_entry: str) -> None:
    stripped = mount_entry.strip()
    if len(stripped) >= 2 and stripped[0].isalpha() and stripped[1] == ":":
        colon_idx = stripped.find(":", 2)
        src_raw = stripped[:colon_idx].strip() if colon_idx != -1 else stripped
    else:
        src_raw = stripped.split(":", 1)[0].strip()
    if not src_raw:
        raise PolyCTFSecurityError("Empty bind mount source is forbidden")
    lowered = mount_entry.lower()
    if any(tok in lowered for tok in ("incus.sock", "docker.sock", "unix.socket", "/var/lib/incus", "/run/incus")):
        raise PolyCTFSecurityError(f"Container socket mount blocked: {mount_entry!r}")

    norm_posix = _normalize_mount_source(src_raw)
    if norm_posix in ("/", "/etc") or norm_posix.startswith("/etc/"):
        raise PolyCTFSecurityError(f"Dangerous bind mount blocked: {src_raw!r}")

    resolved = Path(os.path.realpath(os.path.expanduser(src_raw)))

    def _under(base: Path) -> bool:
        return resolved == base or base in resolved.parents

    exact_only: list[Path] = [Path("/")]
    tree_blocked: list[Path] = [Path(p) for p in _BLOCKED_SYSTEM_PREFIXES]
    tree_blocked.extend(Path(os.path.realpath(p)) for p in _BLOCKED_SYSTEM_PREFIXES)
    home_env = os.environ.get("HOME")
    if home_env:
        home = Path(os.path.realpath(os.path.expanduser(home_env)))
        exact_only.append(home)
        tree_blocked.extend(home / sub for sub in _BLOCKED_HOME_SUBPATHS)
    for env_key in ("POLYCTF_STATE_DIR", "POLYCTF_HOME"):
        state_env = os.environ.get(env_key)
        if state_env:
            tree_blocked.append(Path(os.path.realpath(os.path.expanduser(state_env))))
    if resolved in exact_only or any(_under(base) for base in tree_blocked):
        raise PolyCTFSecurityError(f"Dangerous bind mount blocked: {src_raw!r}")


def _version_sort_key(text: str) -> list[tuple[int, int | str]]:
    parts = re.split(r"([0-9]+)", text)
    return [(0, int(p)) if p.isdigit() else (1, p) for p in parts if p]


def resolve_incus_image(os_id: str, run_fn: Any = subprocess.run) -> str:
    """Resolve an active Incus remote image alias dynamically without hardcoded releases."""
    clean_os = normalize_os_id(os_id)
    direct = f"images:{clean_os}"
    if not shutil.which("incus"):
        return direct
    try:
        probe = run_fn(
            ["incus", "image", "info", direct],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if probe.returncode == 0:
            return direct
    except (OSError, subprocess.SubprocessError):
        return direct
    arch = platform.machine().lower()
    incus_arch = "arm64" if arch in ("arm64", "aarch64") else "amd64"
    try:
        listing = run_fn(
            [
                "incus",
                "image",
                "list",
                "images:",
                clean_os,
                f"architecture={incus_arch}",
                "type=container",
                "--format",
                "csv",
                "-c",
                "l",
            ],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return direct
    if listing.returncode != 0:
        return direct
    aliases: list[str] = []
    prefix = f"{clean_os}/"
    for line in (listing.stdout or "").splitlines():
        for token in line.replace(",", "\n").splitlines():
            tok = re.sub(r"\s+\(\d+[^)]*\)$", "", token.strip())
            if tok.startswith(prefix) and tok.count("/") == 1 and "cloud" not in tok:
                aliases.append(tok)
    if not aliases:
        return direct
    best = max(sorted(set(aliases)), key=_version_sort_key)
    return f"images:{best}"


def ensure_incus_network(network_name: str = "polyctf-net", run_fn: Any = subprocess.run) -> str:
    """Ensure requested Incus network exists or fall back cleanly to incusbr0."""
    clean_net = validate_identifier(network_name, "network_name")
    if not shutil.which("incus"):
        return clean_net
    for candidate in (clean_net, "incusbr0"):
        try:
            proc = run_fn(
                ["incus", "network", "show", candidate],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            if proc.returncode == 0:
                return candidate
        except (OSError, subprocess.SubprocessError):
            return clean_net
    return "incusbr0"


def run_container_cmd(cmd: list[str], timeout: int = 180) -> subprocess.CompletedProcess[str]:
    """Execute a container CLI command and translate failures into readable RuntimeErrors."""
    try:
        return subprocess.run(
            cmd,
            check=True,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"Container command timed out after {timeout}s: {' '.join(cmd)}") from exc
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or "").strip()
        msg = f"Container command failed (rc={exc.returncode}): {' '.join(cmd)}"
        if detail:
            msg = f"{msg} | {detail.splitlines()[-1]}"
        raise RuntimeError(msg) from None


def build_container_cmd(
    spec: ContainerLaunchSpec,
    allow_system_containers: bool = False,
) -> list[str]:
    """Build an isolated system container launch command without privilege escalation."""
    if not allow_system_containers:
        raise PolyCTFSecurityError(
            "System containers require explicit opt-in (allow_system_containers=True)"
        )
    name = validate_identifier(spec.name, "container_name")
    validate_identifier(spec.track_id, "track_id")
    os_id = normalize_os_id(spec.os_id)
    network = validate_identifier(spec.network_name, "network_name")

    profile = CONTAINER_PROFILES.get(spec.host_os)
    if profile is None:
        raise PolyCTFSecurityError(
            f"Unsupported host OS for system containers: {spec.host_os!r}"
        )
    if os_id not in profile["oses"]:
        raise PolyCTFSecurityError(
            f"OS {os_id!r} is not allowed in container track on host {spec.host_os!r}"
        )

    for mount in spec.bind_mounts:
        _validate_bind_mount(mount)

    for guest_port, host_port in sorted(spec.port_forwards.items()):
        validate_port(guest_port, "guest_port")
        validate_port(host_port, "host_port")

    runtime = spec.runtime.strip().lower()
    if runtime == "incus":
        return [
            "incus",
            "launch",
            f"images:{os_id}",
            name,
            "--network",
            network,
            "--config",
            "security.privileged=false",
            "--config",
            "security.nesting=false",
        ]

    if runtime in ("jail", "bastille"):
        return [
            "jail",
            "-c",
            f"name={name}",
            f"host.hostname={name}",
            "vnet",
            "enforce_statfs=2",
            "persist",
        ]

    if runtime in ("podman", "docker"):
        cmd = [runtime, "run", "-d", "--name", name, "--hostname", name]
        for guest_port, host_port in sorted(spec.port_forwards.items()):
            cmd.extend(["-p", f"127.0.0.1:{host_port}:{guest_port}"])
        cmd.extend([f"docker.io/library/{os_id}:latest", "sleep", "infinity"])
        return cmd

    if runtime in ("zone", "lxzone", "zadm"):
        return [
            "zonecfg",
            "-z",
            name,
            f"create -b; set brand=sparse; set ip-type=exclusive; add net; set physical={name}0; set global-nic={network}; end; verify; commit",
        ]

    raise PolyCTFSecurityError(f"Unsupported system container runtime: {spec.runtime!r}")


def build_incus_proxy_cmds(
    name: str,
    port_forwards: dict[int, int],
) -> list[list[str]]:
    """Build loopback-only Incus proxy device commands matching declared port forwards."""
    clean_name = validate_identifier(name, "container_name")
    cmds: list[list[str]] = []
    for guest_port, host_port in sorted(port_forwards.items()):
        g_port = validate_port(guest_port, "guest_port")
        h_port = validate_port(host_port, "host_port")
        cmds.append(
            [
                "incus",
                "config",
                "device",
                "add",
                clean_name,
                f"port-{g_port}",
                "proxy",
                f"listen=tcp:127.0.0.1:{h_port}",
                f"connect=tcp:127.0.0.1:{g_port}",
            ]
        )
    return cmds


def stop_container_cmd(runtime: str, name: str) -> list[str]:
    """Return the non-elevated stop command for a running system container."""
    clean_name = validate_identifier(name, "container_name")
    rt = runtime.strip().lower()
    if rt == "incus":
        return ["incus", "stop", clean_name]
    if rt in ("jail", "bastille"):
        return ["jail", "-r", clean_name]
    if rt in ("podman", "docker"):
        return [rt, "rm", "-f", clean_name]
    if rt in ("zone", "lxzone", "zadm"):
        return ["zoneadm", "-z", clean_name, "halt"]
    raise PolyCTFSecurityError(f"Unsupported system container runtime: {runtime!r}")


def delete_container_cmd(runtime: str, name: str) -> list[str]:
    """Return the cleanup command that removes a stopped container when required."""
    clean_name = validate_identifier(name, "container_name")
    rt = runtime.strip().lower()
    if rt == "incus":
        return ["incus", "delete", "--force", clean_name]
    return []
