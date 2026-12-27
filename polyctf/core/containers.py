"""Unprivileged-safe system container runtime detection and command builders."""

from __future__ import annotations

import os
import platform
import posixpath
import re
import shlex
import shutil
import socket
import subprocess
import sys
import time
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


def resolve_host_ssh_pubkey() -> str:
    """Return the first readable SSH public key for the current host user."""
    explicit = os.environ.get("POLYCTF_SSH_PUBKEY", "").strip()
    if explicit:
        return explicit
    ssh_dir = Path.home() / ".ssh"
    for key_name in ("id_ed25519.pub", "id_ecdsa.pub", "id_rsa.pub"):
        candidate = ssh_dir / key_name
        if candidate.is_file():
            content = candidate.read_text(encoding="utf-8", errors="ignore").strip()
            if content:
                return content
    raise RuntimeError(
        "No host SSH public key found (checked POLYCTF_SSH_PUBKEY and ~/.ssh/id_{ed25519,ecdsa,rsa}.pub)."
    )


def _extract_incus_proxy_ssh(cmd: list[str]) -> tuple[str, int] | None:
    """Return (container_name, host_port) when cmd adds an Incus port-22 proxy device."""
    if (
        len(cmd) >= 9
        and cmd[0] == "incus"
        and cmd[1:4] == ["config", "device", "add"]
        and cmd[5] == "port-22"
        and cmd[6] == "proxy"
    ):
        for token in cmd[7:]:
            if token.startswith("listen=tcp:127.0.0.1:"):
                raw_port = token.rsplit(":", 1)[-1]
                if raw_port.isdigit():
                    return cmd[4], int(raw_port)
    return None


def _render_incus_ssh_provision_script(pubkey: str, ssh_user: str = "") -> str:
    """Build a POSIX shell script to install, configure, and start sshd inside an Incus container."""
    q_pub = shlex.quote(pubkey.strip())
    q_extra = shlex.quote(ssh_user.strip()) if ssh_user.strip() and ssh_user.strip() != "root" else "''"
    return "\n".join(
        [
            "set -eu",
            f"PUBKEY={q_pub}",
            f"EXTRA_USER={q_extra}",
            "install_ssh() {",
            "  if command -v sshd >/dev/null 2>&1 || [ -x /usr/sbin/sshd ]; then return 0; fi",
            "  if command -v apk >/dev/null 2>&1; then",
            "    apk add --no-cache openssh",
            "  elif command -v apt-get >/dev/null 2>&1; then",
            "    apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y openssh-server",
            "  elif command -v dnf >/dev/null 2>&1; then",
            "    dnf install -y openssh-server",
            "  elif command -v pacman >/dev/null 2>&1; then",
            "    pacman -Sy --noconfirm --needed openssh",
            "  elif command -v xbps-install >/dev/null 2>&1; then",
            "    xbps-install -Sy openssh",
            "  else",
            "    echo 'Unsupported package manager for sshd provisioning' >&2; exit 1",
            "  fi",
            "}",
            "attempt=0",
            "until install_ssh; do",
            "  attempt=$((attempt + 1))",
            "  if [ \"$attempt\" -ge 5 ]; then exit 1; fi",
            "  sleep 2",
            "done",
            "mkdir -p /etc/ssh /run/sshd",
            "ssh-keygen -A >/dev/null 2>&1 || true",
            "if [ -f /etc/ssh/sshd_config ]; then",
            "  {",
            "    printf 'PermitRootLogin yes\\nPubkeyAuthentication yes\\n'",
            "    grep -Ev '^[[:space:]]*(PermitRootLogin|PubkeyAuthentication)[[:space:]]+' /etc/ssh/sshd_config || true",
            "  } > /etc/ssh/sshd_config.polyctf",
            "  mv /etc/ssh/sshd_config.polyctf /etc/ssh/sshd_config",
            "fi",
            "install_key() {",
            "  _u=\"$1\"; _home=\"$2\"",
            "  mkdir -p \"${_home}/.ssh\"",
            "  chmod 0700 \"${_home}/.ssh\"",
            "  if [ -f \"${_home}/.ssh/authorized_keys\" ] && grep -qxF \"${PUBKEY}\" \"${_home}/.ssh/authorized_keys\" 2>/dev/null; then",
            "    :",
            "  else",
            "    printf '%s\\n' \"${PUBKEY}\" >> \"${_home}/.ssh/authorized_keys\"",
            "  fi",
            "  chmod 0600 \"${_home}/.ssh/authorized_keys\"",
            "  chown -R \"${_u}:${_u}\" \"${_home}/.ssh\" 2>/dev/null || chown -R \"${_u}\" \"${_home}/.ssh\" 2>/dev/null || true",
            "  if [ -f /etc/shadow ] && grep -q \"^${_u}:!\" /etc/shadow 2>/dev/null; then",
            "    sed -i \"s/^${_u}:!/${_u}:*/\" /etc/shadow",
            "  fi",
            "}",
            "install_key root /root",
            "if [ -n \"${EXTRA_USER}\" ]; then",
            "  if ! id \"${EXTRA_USER}\" >/dev/null 2>&1; then",
            "    if command -v adduser >/dev/null 2>&1 && adduser --help 2>&1 | grep -q -- '-D'; then",
            "      adduser -D -s /bin/sh \"${EXTRA_USER}\"",
            "    elif command -v useradd >/dev/null 2>&1; then",
            "      useradd -m -s /bin/sh \"${EXTRA_USER}\"",
            "    fi",
            "  fi",
            "  _ehome=\"$(eval printf '%s' \"~${EXTRA_USER}\")\"",
            "  install_key \"${EXTRA_USER}\" \"${_ehome}\"",
            "fi",
            "if ! pgrep -x sshd >/dev/null 2>&1; then",
            "  if command -v rc-service >/dev/null 2>&1 && [ -f /etc/init.d/sshd ]; then",
            "    rc-service sshd start >/dev/null 2>&1 || /usr/sbin/sshd",
            "  elif command -v systemctl >/dev/null 2>&1; then",
            "    systemctl start sshd >/dev/null 2>&1 || systemctl start ssh >/dev/null 2>&1 || /usr/sbin/sshd",
            "  else",
            "    /usr/sbin/sshd",
            "  fi",
            "fi",
        ]
    ) + "\n"


def wait_for_ssh_banner(host: str, port: int, timeout: float = 30.0) -> str:
    """Poll host:port until an OpenSSH banner ('SSH-...') is received."""
    deadline = time.monotonic() + timeout
    last_err = ""
    while time.monotonic() < deadline:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2.0)
        try:
            sock.connect((host, port))
            data = sock.recv(128)
            if data.startswith(b"SSH-"):
                return data.decode("ascii", errors="replace").strip()
            last_err = f"non-SSH response: {data!r}"
        except OSError as exc:
            last_err = str(exc)
        finally:
            sock.close()
        time.sleep(0.5)
    raise RuntimeError(
        f"Incus SSH proxy {host}:{port} did not return an SSH banner within {timeout:.0f}s ({last_err})."
    )


def provision_incus_ssh(
    name: str,
    host_port: int,
    pubkey: str | None = None,
    ssh_user: str = "",
    run_fn: Any = subprocess.run,
    wait_fn: Any = wait_for_ssh_banner,
    timeout: int = 120,
) -> str:
    """Install/start sshd, authorize pubkey, and wait for a live SSH banner on host_port."""
    clean_name = validate_identifier(name, "container_name")
    h_port = validate_port(host_port, "host_port")
    if not ssh_user and clean_name.startswith("polyctf-attackbox-"):
        ssh_user = clean_name.removeprefix("polyctf-attackbox-")
    key_text = pubkey if pubkey is not None else resolve_host_ssh_pubkey()
    script = _render_incus_ssh_provision_script(key_text, ssh_user=ssh_user)
    try:
        proc = run_fn(
            ["incus", "exec", clean_name, "--", "/bin/sh", "-s"],
            input=script,
            check=True,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"Incus sshd provisioning timed out for '{clean_name}' after {timeout}s") from exc
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or "").strip()
        msg = f"Incus sshd provisioning failed for '{clean_name}' (rc={exc.returncode})"
        if detail:
            msg = f"{msg} | {detail.splitlines()[-1]}"
        raise RuntimeError(msg) from None
    _ = proc
    return str(wait_fn("127.0.0.1", h_port))


def run_container_cmd(cmd: list[str], timeout: int = 180) -> subprocess.CompletedProcess[str]:
    """Execute a container CLI command and translate failures into readable RuntimeErrors."""
    try:
        proc = subprocess.run(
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
    ssh_proxy = _extract_incus_proxy_ssh(cmd)
    if ssh_proxy is not None:
        provision_incus_ssh(ssh_proxy[0], ssh_proxy[1])
    return proc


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
