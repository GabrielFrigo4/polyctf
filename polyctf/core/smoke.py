"""Non-destructive host environment smoke test with Portuguese fix hints."""

from __future__ import annotations

import platform
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from polyctf.core.containers import detect_container_host, probe_container_runtimes
from polyctf.core.hypervisor import (
    default_vm_driver,
    detect_host_accel,
    detect_iso_tool,
    detect_qemu_binary,
    doctor,
)


def _detect_linux_distro_hint() -> str:
    if not sys.platform.startswith("linux"):
        return detect_container_host()
    os_release = Path("/etc/os-release")
    if not os_release.is_file():
        return "linux"
    try:
        text = os_release.read_text(encoding="utf-8", errors="replace").lower()
    except OSError:
        return "linux"
    for key in ("fedora", "arch", "ubuntu", "debian", "alpine", "rocky"):
        if f"id={key}" in text or f'id="{key}"' in text or key in text:
            return key
    return "linux"


_VM_INSTALL_HINTS: dict[str, str] = {
    "freebsd": "Habilite bhyve no kernel (kldload vmm) e instale sysutils/bhyve-firmware.",
    "openbsd": "Habilite vmd no OpenBSD (rcctl enable vmd && rcctl start vmd).",
    "illumos": "Habilite bhyve/zones no OmniOS (pkg install pkg:/system/zones/brand/bhyve) e use zoneadm/zadm.",
    "windows": "winget install SoftwareFreedomConservancy.QEMU (adicione C:\\Program Files\\qemu ao PATH)",
    "netbsd": "pkgin install qemu",
    "darwin": "brew install qemu",
    "fedora": "sudo dnf install qemu-system-x86 qemu-img",
    "arch": "sudo pacman -S qemu-full",
    "alpine": "doas apk add qemu-system-x86_64 qemu-img",
}

_ACCEL_FIX_HINTS: dict[str, str] = {
    "windows": (
        "No PowerShell como Administrador (Windows 11 Home ou Pro): "
        "DISM /online /Enable-Feature /FeatureName:HypervisorPlatform /All e reinicie."
    ),
    "linux": "sudo usermod -aG kvm $USER (faça logout/login e confirme VT-x ou AMD-V ativo na BIOS).",
    "netbsd": "Adicione o usuário ao grupo nvmm e carregue o módulo nvmm no kernel.",
    "freebsd": "Carregue o módulo vmm (doas kldload vmm) e confirme VT-x/AMD-V ativo na BIOS.",
    "openbsd": "Ative o serviço vmd (doas rcctl enable vmd && doas rcctl start vmd).",
    "illumos": "Confirme VT-x/AMD-V com EPT/SVM (bhhwcompat) e suporte a bhyve em branded zones.",
    "darwin": "Verifique sysctl kern.hv_support (deve ser 1) e QEMU compilado com suporte HVF.",
}


def _vm_driver_install_hint(host_os: str, distro: str) -> str:
    return (
        _VM_INSTALL_HINTS.get(host_os)
        or _VM_INSTALL_HINTS.get(distro)
        or "sudo apt install qemu-system-x86 qemu-utils"
    )


def _accel_fix_hint(host_os: str) -> str:
    return _ACCEL_FIX_HINTS.get(
        host_os,
        "Verifique se a virtualização por hardware está ativada na BIOS/UEFI.",
    )


def run_doctor_smoke(data_dir: Path, timeout_sec: float = 5.0) -> dict[str, Any]:
    """Execute a safe, non-destructive environment self-test and return Portuguese diagnostics."""
    t0 = time.monotonic()
    timeout = max(1.0, min(10.0, float(timeout_sec)))
    info = doctor()
    host_os = str(info.get("host_os") or detect_container_host())
    vm_driver = str(info.get("vm_driver") or default_vm_driver())
    distro = _detect_linux_distro_hint()
    checks: list[dict[str, Any]] = []

    py_ok = sys.version_info >= (3, 11)
    checks.append(
        {
            "id": "python",
            "label": "Interpretador Python",
            "status": "pass" if py_ok else "fail",
            "detail": f"Python {platform.python_version()} ({platform.machine()})",
            "fix_pt": None if py_ok else "Instale Python 3.11 ou superior.",
        }
    )

    state_ok = False
    state_err = ""
    try:
        data_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=data_dir, prefix=".polyctf-smoke-", delete=True) as fp:
            fp.write(b"ok")
            fp.flush()
        state_ok = True
    except OSError as exc:
        state_err = str(exc)
    checks.append(
        {
            "id": "state_dir",
            "label": "Diretório de estado local",
            "status": "pass" if state_ok else "fail",
            "detail": str(data_dir) if state_ok else f"Sem permissão de escrita: {state_err}",
            "fix_pt": None if state_ok else f"Verifique permissões de escrita em {data_dir} ou defina POLYCTF_HOME.",
        }
    )

    loop_ok = False
    loop_detail = ""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind(("127.0.0.1", 0))
            sock.listen(1)
            port = sock.getsockname()[1]
        loop_ok = True
        loop_detail = f"Bind local validado em 127.0.0.1:{port}"
    except OSError as exc:
        loop_detail = f"Falha ao abrir porta local: {exc}"
    checks.append(
        {
            "id": "loopback",
            "label": "Rede local isolada (127.0.0.1)",
            "status": "pass" if loop_ok else "fail",
            "detail": loop_detail,
            "fix_pt": None if loop_ok else "Verifique se o firewall ou antivírus bloqueia conexões locais em 127.0.0.1.",
        }
    )

    vm_binaries_ok = False
    if host_os == "freebsd":
        bhyve_path = shutil.which("bhyve")
        vm_binaries_ok = bool(bhyve_path)
        checks.append(
            {
                "id": "vm_driver",
                "label": "Driver de VM (bhyve)",
                "status": "pass" if vm_binaries_ok else "warn",
                "detail": f"{bhyve_path} pronto (driver único do FreeBSD)"
                if vm_binaries_ok
                else "bhyve ausente no PATH (modo simulação/dry-run ativo)",
                "fix_pt": None if vm_binaries_ok else _vm_driver_install_hint(host_os, distro),
            }
        )
    elif host_os == "openbsd":
        vmctl_path = shutil.which("vmctl")
        vm_binaries_ok = bool(vmctl_path)
        checks.append(
            {
                "id": "vm_driver",
                "label": "Driver de VM (vmm/vmctl)",
                "status": "pass" if vm_binaries_ok else "warn",
                "detail": f"{vmctl_path} pronto (driver único do OpenBSD)"
                if vm_binaries_ok
                else "vmctl ausente no PATH (modo simulação/dry-run ativo)",
                "fix_pt": None if vm_binaries_ok else _vm_driver_install_hint(host_os, distro),
            }
        )
    elif host_os == "illumos":
        bhyve_path = shutil.which("bhyve")
        zoneadm_path = shutil.which("zoneadm")
        vm_binaries_ok = bool(bhyve_path and zoneadm_path)
        checks.append(
            {
                "id": "vm_driver",
                "label": "Driver de VM (bhyve / zones)",
                "status": "pass" if vm_binaries_ok else "warn",
                "detail": f"{bhyve_path} + {zoneadm_path} prontos (driver nativo do illumos)"
                if vm_binaries_ok
                else "bhyve/zoneadm ausentes no PATH (modo simulação/dry-run ativo)",
                "fix_pt": None if vm_binaries_ok else _vm_driver_install_hint(host_os, distro),
            }
        )
    else:
        qemu_name = detect_qemu_binary()
        qemu_path = shutil.which(qemu_name)
        qemu_img = shutil.which("qemu-img")
        qemu_ver = ""
        if qemu_path:
            try:
                res = subprocess.run(
                    [qemu_path, "--version"],
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=min(3.0, timeout),
                )
                first_line = (res.stdout or res.stderr).strip().splitlines()
                qemu_ver = first_line[0] if first_line else qemu_name
            except (OSError, subprocess.TimeoutExpired):
                qemu_ver = qemu_name
        vm_binaries_ok = bool(qemu_path and qemu_img)
        if vm_binaries_ok:
            checks.append(
                {
                    "id": "vm_driver",
                    "label": f"Driver de VM ({vm_driver})",
                    "status": "pass",
                    "detail": f"{qemu_ver} + qemu-img prontos",
                    "fix_pt": None,
                }
            )
        else:
            missing = [n for n, p in ((qemu_name, qemu_path), ("qemu-img", qemu_img)) if not p]
            checks.append(
                {
                    "id": "vm_driver",
                    "label": f"Driver de VM ({vm_driver})",
                    "status": "warn",
                    "detail": f"Ausente no PATH: {', '.join(missing)} (modo simulação/dry-run ativo)",
                    "fix_pt": _vm_driver_install_hint(host_os, distro),
                }
            )

    accel, cpu_model = detect_host_accel()
    win_virt = info.get("windows_virtualization") or {}
    if accel != "unavailable":
        accel_status = "pass"
        accel_detail = f"Aceleração nativa ativa: {accel} (CPU: {cpu_model})"
        accel_fix = None
    elif host_os == "windows" and win_virt.get("whpx_dll_present"):
        accel_status = "warn"
        accel_detail = "WinHvPlatform.dll detectado, mas QEMU instalado sem suporte WHPX."
        accel_fix = _vm_driver_install_hint(host_os, distro)
    else:
        accel_status = "warn"
        accel_detail = f"Aceleração nativa indisponível para {vm_driver} (sem fallback TCG)."
        accel_fix = _accel_fix_hint(host_os)
    checks.append(
        {
            "id": "accel",
            "label": "Aceleração de hardware",
            "status": accel_status,
            "detail": accel_detail,
            "fix_pt": accel_fix,
        }
    )

    runtimes = probe_container_runtimes()
    active_rt = [k for k, v in runtimes.items() if v]
    if host_os in ("windows", "darwin", "openbsd", "netbsd"):
        ct_status = "pass"
        ct_detail = "Este sistema não usa containers nativos de SO; AttackBox usa máquina virtual."
        ct_fix = None
    elif active_rt:
        ct_status = "pass"
        ct_detail = f"Motores de container detectados: {', '.join(sorted(active_rt))}"
        ct_fix = None
        if host_os == "linux" and runtimes.get("incus"):
            try:
                inc_res = subprocess.run(
                    ["incus", "info", "--project", "default"],
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=min(3.0, timeout),
                )
                if inc_res.returncode != 0:
                    ct_status = "warn"
                    ct_detail = "Incus instalado, mas sem permissão no socket para o usuário atual."
                    ct_fix = "sudo usermod -aG incus-admin $USER (faça logout/login)."
            except (OSError, subprocess.TimeoutExpired):
                ct_status = "warn"
                ct_detail = "Incus instalado, mas o serviço não respondeu no tempo limite."
                ct_fix = "Verifique se o serviço incus está em execução."
    else:
        ct_status = "warn"
        ct_detail = "Nenhum motor de container detectado (trilhas de máquina virtual continuam funcionando)."
        ct_fix = "Opcional: instale Incus (Linux) ou Bastille/Jails (FreeBSD) para containers de sistema."
    checks.append(
        {
            "id": "container_runtime",
            "label": "Suporte a containers",
            "status": ct_status,
            "detail": ct_detail,
            "fix_pt": ct_fix,
        }
    )

    iso_tool = detect_iso_tool() or "python-iso9660 (embutido)"
    checks.append(
        {
            "id": "iso_builder",
            "label": "Gerador de imagem de seed (ISO)",
            "status": "pass",
            "detail": iso_tool,
            "fix_pt": None,
        }
    )

    has_fail = any(c["status"] == "fail" for c in checks)
    if has_fail:
        mode = "error"
        summary = "Há falhas essenciais que impedem a operação local. Siga as correções abaixo."
    elif not vm_binaries_ok:
        mode = "dry_run"
        summary = f"Interface, Academia e Desafios web prontos; configure {vm_driver} para rodar VMs reais."
    elif accel == "unavailable":
        mode = "degraded"
        summary = f"Driver {vm_driver} detectado, mas aceleração por hardware está indisponível."
    else:
        mode = "ready"
        summary = f"Ambiente pronto para operar com {vm_driver} ({accel})."

    return {
        "ok": not has_fail,
        "mode": mode,
        "host_os": host_os,
        "vm_driver": vm_driver,
        "distro_hint": distro,
        "summary_pt": summary,
        "checks": checks,
        "duration_ms": int((time.monotonic() - t0) * 1000),
    }
