"""Real FreeBSD container lifecycle helper (Bastille jails and Linuxulator jails)."""

from __future__ import annotations

import ipaddress
import re
import shutil
import subprocess
import tarfile
import urllib.request
from pathlib import Path
from typing import Any

from polyctf.core.freebsd_bhyve import detect_priv_prefix
from polyctf.core.security import PolyCTFSecurityError, validate_identifier

BASTILLE_IP_PREFIX = "192.168.10."
BASTILLE_IP_RANGE = range(50, 240)
ALPINE_MINIROOTFS_URL = "https://dl-cdn.alpinelinux.org/alpine/v3.21/releases/x86_64/alpine-minirootfs-3.21.3-x86_64.tar.gz"


def detect_bastille_release(priv: list[str]) -> str | None:
    """Return a bootstrapped Bastille release name if available on the host."""
    if not shutil.which("bastille"):
        return None
    rel_dir = Path("/usr/local/bastille/releases")
    if rel_dir.is_dir():
        releases = sorted(
            (p.name for p in rel_dir.iterdir() if p.is_dir() and "-RELEASE" in p.name),
            reverse=True,
        )
        if releases:
            return releases[0]
    try:
        res = subprocess.run([*priv, "bastille", "list", "releases"], check=False, capture_output=True, text=True, timeout=10)
        for line in res.stdout.splitlines():
            tok = line.strip()
            if "-RELEASE" in tok:
                return tok.split()[0]
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def allocate_bastille_ip(priv: list[str]) -> str:
    """Pick an unused IPv4 address on bastille0."""
    used: set[str] = set()
    if shutil.which("bastille"):
        res = subprocess.run([*priv, "bastille", "list", "all"], check=False, capture_output=True, text=True, timeout=10)
        for match in re.findall(r"\b192\.168\.10\.\d+\b", res.stdout):
            used.add(match)
    for octet in BASTILLE_IP_RANGE:
        cand = f"{BASTILLE_IP_PREFIX}{octet}"
        if cand not in used:
            return cand
    raise PolyCTFSecurityError("Sem IPs livres disponíveis em bastille0 (192.168.10.0/24).")


def start_freebsd_bastille_jail(name: str, log_path: Path) -> dict[str, Any]:
    """Create and start a real FreeBSD Bastille thinjail with exec verification."""
    clean_name = validate_identifier(name, "container_name").replace("-", "_")
    priv = detect_priv_prefix()
    release = detect_bastille_release(priv)
    if not release:
        raise PolyCTFSecurityError("Nenhuma release Bastille encontrada em /usr/local/bastille/releases.")
    ip_addr = allocate_bastille_ip(priv)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    create_cmd = [*priv, "bastille", "create", clean_name, release, ip_addr]
    res = subprocess.run(create_cmd, check=False, capture_output=True, text=True, timeout=180)
    log_path.write_text((res.stdout or "") + "\n" + (res.stderr or ""), encoding="utf-8")
    if res.returncode != 0:
        tail = "\n".join(((res.stderr or res.stdout or "").strip()).splitlines()[-10:])
        raise RuntimeError(f"bastille create falhou (rc={res.returncode}): {tail}")
    # Verify jail is truly accessible.
    verify = subprocess.run(
        [*priv, "jexec", clean_name, "/bin/sh", "-c", "uname -a && freebsd-version"],
        check=False,
        capture_output=True,
        text=True,
        timeout=15,
    )
    if verify.returncode != 0:
        destroy_freebsd_container("bastille", clean_name)
        raise RuntimeError(f"Jail '{clean_name}' criada mas jexec falhou: {verify.stderr.strip()}")
    return {
        "name": clean_name,
        "runtime": "bastille",
        "ip": ip_addr,
        "exec_cmd": [*priv, "jexec", clean_name, "/bin/sh"],
        "console_command": f"jexec {clean_name} /bin/sh",
        "uname": verify.stdout.strip(),
        "log_path": str(log_path),
    }


def _bootstrap_alpine_rootfs(rootfs: Path, cache_dir: Path) -> None:
    """Download and extract a minimal Alpine rootfs for FreeBSD Linuxulator jails."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    tarball = cache_dir / "alpine-minirootfs-3.21.3-x86_64.tar.gz"
    if not tarball.is_file() or tarball.stat().st_size < 1024 * 1024:
        tmp = tarball.with_suffix(".part")
        urllib.request.urlretrieve(ALPINE_MINIROOTFS_URL, tmp)
        tmp.replace(tarball)
    rootfs.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tarball, "r:gz") as tf:
        tf.extractall(rootfs, filter="tar")


def start_freebsd_linuxulator_jail(
    name: str,
    rootfs: Path,
    cache_dir: Path,
    log_path: Path,
) -> dict[str, Any]:
    """Create and start a real Alpine Linuxulator jail on FreeBSD."""
    clean_name = validate_identifier(name, "container_name").replace("-", "_")
    priv = detect_priv_prefix()
    if not Path("/compat/linux").is_dir():
        raise PolyCTFSecurityError("Linuxulator (/compat/linux) não disponível no host FreeBSD.")
    if not (rootfs / "bin" / "sh").exists():
        _bootstrap_alpine_rootfs(rootfs, cache_dir)
    # Prepare mount points inside the jail rootfs.
    for sub in ("dev", "proc", "sys"):
        (rootfs / sub).mkdir(parents=True, exist_ok=True)
    subprocess.run([*priv, "jail", "-r", clean_name], check=False, capture_output=True, timeout=10)
    cmd = [
        *priv,
        "jail",
        "-c",
        f"name={clean_name}",
        f"host.hostname={clean_name}",
        f"path={rootfs}",
        "ip4=inherit",
        "mount.devfs",
        "persist",
    ]
    res = subprocess.run(cmd, check=False, capture_output=True, text=True, timeout=30)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text((res.stdout or "") + "\n" + (res.stderr or ""), encoding="utf-8")
    if res.returncode != 0:
        tail = "\n".join(((res.stderr or res.stdout or "").strip()).splitlines()[-10:])
        raise RuntimeError(f"jail -c falhou (rc={res.returncode}): {tail}")
    # Mount linprocfs/linsysfs best-effort for Linux userland compatibility.
    subprocess.run([*priv, "mount", "-t", "linprocfs", "linprocfs", str(rootfs / "proc")], check=False, capture_output=True, timeout=10)
    verify = subprocess.run(
        [*priv, "jexec", clean_name, "/bin/sh", "-c", "uname -a"],
        check=False,
        capture_output=True,
        text=True,
        timeout=15,
    )
    if verify.returncode != 0:
        destroy_freebsd_container("jail", clean_name, rootfs=rootfs)
        raise RuntimeError(f"Linuxulator jail '{clean_name}' falhou no jexec: {verify.stderr.strip()}")
    return {
        "name": clean_name,
        "runtime": "jail",
        "ip": "127.0.0.1",
        "exec_cmd": [*priv, "jexec", clean_name, "/bin/sh"],
        "console_command": f"jexec {clean_name} /bin/sh",
        "uname": verify.stdout.strip(),
        "log_path": str(log_path),
    }


def destroy_freebsd_container(runtime: str, name: str, rootfs: Path | None = None) -> bool:
    """Stop and remove a FreeBSD Bastille or Linuxulator jail cleanly."""
    clean_name = validate_identifier(name, "container_name").replace("-", "_")
    priv = detect_priv_prefix()
    if rootfs is not None:
        for mp in ("proc", "sys", "dev"):
            target = rootfs / mp
            if target.exists():
                subprocess.run([*priv, "umount", "-f", str(target)], check=False, capture_output=True, timeout=10)
    if runtime == "bastille" and shutil.which("bastille"):
        subprocess.run(
            [*priv, "bastille", "stop", clean_name],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
        res = subprocess.run(
            [*priv, "bastille", "destroy", "-f", clean_name],
            input="y\n",
            check=False,
            capture_output=True,
            text=True,
            timeout=60,
        )
        return res.returncode == 0
    res = subprocess.run([*priv, "jail", "-r", clean_name], check=False, capture_output=True, text=True, timeout=20)
    return res.returncode == 0
