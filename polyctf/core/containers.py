"""Unprivileged-safe system container runtime detection and command builders."""

from __future__ import annotations

import os
import shutil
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


def probe_container_runtimes() -> dict[str, Any]:
    """Probe available system and OCI container CLI binaries on PATH."""
    binaries = ("incus", "bastille", "jail", "zoneadm", "zadm", "podman", "docker")
    return {name: bool(shutil.which(name)) for name in binaries}


def _validate_bind_mount(mount_entry: str) -> None:
    src_raw = mount_entry.split(":", 1)[0].strip()
    if not src_raw:
        raise PolyCTFSecurityError("Empty bind mount source is forbidden")
    lowered = mount_entry.lower()
    if any(tok in lowered for tok in ("incus.sock", "docker.sock", "unix.socket", "/var/lib/incus", "/run/incus")):
        raise PolyCTFSecurityError(f"Container socket mount blocked: {mount_entry!r}")
    resolved = Path(src_raw).expanduser().resolve(strict=False)
    forbidden: list[Path] = [Path("/"), Path("/etc")]
    home_env = os.environ.get("HOME")
    if home_env:
        forbidden.append(Path(home_env).expanduser().resolve(strict=False))
    polyctf_home = os.environ.get("POLYCTF_HOME")
    if polyctf_home:
        forbidden.append(Path(polyctf_home).expanduser().resolve(strict=False))
    for blocked in forbidden:
        if resolved == blocked:
            raise PolyCTFSecurityError(f"Dangerous bind mount blocked: {src_raw!r}")
    if resolved == Path("/etc") or Path("/etc") in resolved.parents:
        raise PolyCTFSecurityError(f"Host /etc bind mount blocked: {src_raw!r}")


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

    if runtime in ("zone", "lxzone", "zadm"):
        return [
            "zonecfg",
            "-z",
            name,
            f"create -b; set brand=sparse; set ip-type=exclusive; add net; set physical={name}0; set global-nic={network}; end; verify; commit",
        ]

    raise PolyCTFSecurityError(f"Unsupported system container runtime: {spec.runtime!r}")


def stop_container_cmd(runtime: str, name: str) -> list[str]:
    """Return the non-elevated stop command for a running system container."""
    clean_name = validate_identifier(name, "container_name")
    rt = runtime.strip().lower()
    if rt == "incus":
        return ["incus", "stop", clean_name]
    if rt in ("jail", "bastille"):
        return ["jail", "-r", clean_name]
    if rt in ("zone", "lxzone", "zadm"):
        return ["zoneadm", "-z", clean_name, "halt"]
    raise PolyCTFSecurityError(f"Unsupported system container runtime: {runtime!r}")
