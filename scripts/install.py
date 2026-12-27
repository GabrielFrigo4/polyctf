#!/usr/bin/env python3
"""Cross-platform PolyCTF installer and environment bootstrapper (stdlib only)."""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import stat
import subprocess
import sys
import venv
from pathlib import Path
from typing import Sequence

MIN_PYTHON = (3, 11)
REPO_ROOT = Path(__file__).resolve().parent.parent

TOOLCHAIN_GROUPS: tuple[tuple[str, tuple[tuple[str, tuple[str, ...]], ...]], ...] = (
    (
        "Compiladores e Runtimes",
        (
            ("cc (C/C++)", ("cc", "clang", "gcc")),
            ("node", ("node",)),
            ("perl", ("perl",)),
            ("go", ("go",)),
            ("rustc", ("rustc",)),
            ("lua54", ("lua54", "lua5.4", "lua")),
        ),
    ),
    (
        "Hipervisores e Containers",
        (
            ("qemu-system-x86_64", ("qemu-system-x86_64",)),
            ("bhyve", ("bhyve",)),
            ("incus", ("incus",)),
            ("podman", ("podman",)),
        ),
    ),
)


def detect_host() -> tuple[str, str]:
    """Return a normalized ``(host_os, arch)`` pair for the current machine."""
    raw_sys = platform.system().lower()
    if raw_sys.startswith("darwin"):
        host_os = "macos"
    elif raw_sys.startswith("sunos"):
        host_os = "illumos"
    elif raw_sys.startswith("win"):
        host_os = "windows"
    elif raw_sys in ("linux", "freebsd", "openbsd", "netbsd"):
        host_os = raw_sys
    else:
        host_os = raw_sys or "unknown"
    arch = platform.machine().lower() or "unknown"
    return host_os, arch


def resolve_data_dir() -> Path:
    """Resolve the XDG-compliant PolyCTF data directory, honoring ``POLYCTF_HOME``."""
    override = os.environ.get("POLYCTF_HOME")
    if override:
        return Path(override).expanduser()
    xdg = os.environ.get("XDG_DATA_HOME")
    root = Path(xdg).expanduser() if xdg else Path.home() / ".local" / "share"
    return root / "polyctf"


def ensure_data_dir(data_dir: Path, check_only: bool = False) -> tuple[bool, str]:
    """Ensure ``data_dir`` exists with ``0700`` permissions on POSIX hosts."""
    if check_only:
        if not data_dir.exists():
            return True, f"ausente (seria criado em {data_dir} com modo 0700)"
        if os.name != "nt":
            mode = stat.S_IMODE(data_dir.stat().st_mode)
            if mode & 0o077:
                return False, f"permissões abertas ({oct(mode)}); esperado 0o700 em {data_dir}"
            return True, f"OK ({data_dir}, modo {oct(mode)})"
        return True, f"OK ({data_dir})"

    data_dir.mkdir(parents=True, exist_ok=True)
    if os.name != "nt":
        os.chmod(data_dir, 0o700)
        mode = stat.S_IMODE(data_dir.stat().st_mode)
        return True, f"pronto ({data_dir}, modo {oct(mode)})"
    return True, f"pronto ({data_dir})"


def probe_toolchains() -> list[tuple[str, list[tuple[str, str | None]]]]:
    """Probe optional compilers, runtimes, hypervisors, and container engines."""
    report: list[tuple[str, list[tuple[str, str | None]]]] = []
    for group_name, entries in TOOLCHAIN_GROUPS:
        items: list[tuple[str, str | None]] = []
        for label, candidates in entries:
            found: str | None = None
            for binary in candidates:
                resolved = shutil.which(binary)
                if resolved:
                    found = resolved
                    break
            items.append((label, found))
        report.append((group_name, items))
    return report


def ensure_venv(venv_dir: Path, check_only: bool = False) -> tuple[Path, str]:
    """Create an optional virtual environment in ``venv_dir`` and return its Python path."""
    py_rel = Path("Scripts") / "python.exe" if os.name == "nt" else Path("bin") / "python"
    venv_py = venv_dir / py_rel
    if check_only:
        status = f"presente ({venv_dir})" if venv_py.is_file() else f"ausente (seria criado em {venv_dir})"
        return venv_py, status

    if not venv_py.is_file():
        builder = venv.EnvBuilder(with_pip=True, clear=False)
        builder.create(str(venv_dir))
    return venv_py, f"pronto ({venv_dir})"


def run_doctor(python_exe: Path) -> int:
    """Invoke ``python -m polyctf doctor`` from the repository root."""
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    cmd = [str(python_exe), "-B", "-m", "polyctf", "doctor"]
    proc = subprocess.run(cmd, cwd=str(REPO_ROOT), env=env, check=False)
    return proc.returncode


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for ``scripts/install.py``."""
    parser = argparse.ArgumentParser(
        prog="install.py",
        description="Instalador/bootstrapper multiplataforma do PolyCTF (100% stdlib).",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Modo somente leitura: verifica ambiente sem criar diretórios nem .venv.",
    )
    parser.add_argument(
        "--no-doctor",
        action="store_true",
        help="Não executa 'python3 -m polyctf doctor' ao final.",
    )
    parser.add_argument(
        "--venv",
        action="store_true",
        help="Cria (ou reutiliza) um ambiente virtual local em .venv/.",
    )
    return parser


def print_next_steps(python_cmd: str, used_venv: bool) -> None:
    """Display concise next-step commands after bootstrap completes."""
    print("\nPróximos passos:")
    if used_venv:
        if os.name == "nt":
            print("  Ativar venv : .\\.venv\\Scripts\\Activate.ps1")
        else:
            print("  Ativar venv : . .venv/bin/activate")
    print(f"  Web UI      : {python_cmd} -m polyctf play")
    print("  Atalho Make : make play")
    print(f"  Diagnóstico : {python_cmd} -m polyctf doctor")


def main(argv: Sequence[str] | None = None) -> int:
    """Run the PolyCTF bootstrap sequence and return a POSIX exit code."""
    args = build_parser().parse_args(argv)
    py_ver = sys.version_info[:3]
    py_str = f"{py_ver[0]}.{py_ver[1]}.{py_ver[2]}"
    host_os, arch = detect_host()

    print(f"PolyCTF Installer — Host: {host_os}/{arch} | Python: {py_str}")
    print(f"Repositório: {REPO_ROOT}")

    if py_ver[:2] < MIN_PYTHON:
        print(
            f"[ERRO] Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]}+ é obrigatório (encontrado {py_str}).",
            file=sys.stderr,
        )
        return 1

    print(f"[OK] Python {py_str} atende ao requisito mínimo (>= {MIN_PYTHON[0]}.{MIN_PYTHON[1]}).")

    exit_code = 0

    data_dir = resolve_data_dir()
    ok_dir, dir_msg = ensure_data_dir(data_dir, check_only=args.check)
    tag_dir = "[OK]" if ok_dir else "[AVISO]"
    print(f"{tag_dir} Diretório de dados: {dir_msg}")
    if args.check and not ok_dir:
        exit_code = 1

    active_python = Path(sys.executable)
    if args.venv:
        venv_dir = REPO_ROOT / ".venv"
        venv_py, venv_msg = ensure_venv(venv_dir, check_only=args.check)
        print(f"[OK] Ambiente virtual: {venv_msg}")
        if not args.check and venv_py.is_file():
            active_python = venv_py

    print("\nFerramentas opcionais detectadas:")
    for group_name, items in probe_toolchains():
        print(f"  {group_name}:")
        for label, resolved in items:
            if resolved:
                print(f"    [OK]      {label:<20s} -> {resolved}")
            else:
                print(f"    [AUSENTE] {label:<20s} (opcional)")

    if not args.no_doctor:
        print("\nExecutando diagnóstico (polyctf doctor)...")
        doctor_rc = run_doctor(active_python)
        if doctor_rc != 0:
            print(f"[AVISO] 'polyctf doctor' retornou código {doctor_rc}.", file=sys.stderr)
            if args.check:
                exit_code = doctor_rc

    if os.name == "nt":
        py_display = r".\.venv\Scripts\python.exe" if args.venv and not args.check else "python"
    else:
        py_display = ".venv/bin/python" if args.venv and not args.check else "python3"
    print_next_steps(py_display, used_venv=bool(args.venv and not args.check))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
