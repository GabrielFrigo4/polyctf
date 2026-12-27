"""Command-line interface for PolyCTF."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from polyctf import __version__
from polyctf.core.engine import PolyCTFEngine
from polyctf.core.security import PolyCTFSecurityError
from polyctf.web.daemon import start_web_daemon, stop_web_daemon, web_status
from polyctf.web.server import DEFAULT_WEB_PORT, run_web_server


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level PolyCTF CLI argument parser."""
    parser = argparse.ArgumentParser(prog="polyctf", description="Offline multi-OS local CTF orchestrator.")
    parser.add_argument("--version", action="version", version=f"polyctf {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_doc = sub.add_parser("doctor", help="Check host hypervisor, QEMU, and tooling readiness.")
    p_doc.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output.")

    p_cat = sub.add_parser("catalog", help="Display OS, section, and container profile catalog.")
    p_cat.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output.")

    p_cmp = sub.add_parser("compare", help="Compare track notes and mitigations across OSes.")
    p_cmp.add_argument("track_id")
    p_cmp.add_argument("--os", dest="os_csv", default=None, help="Comma-separated OS list.")

    p_track = sub.add_parser("track", help="List, inspect, or import declarative Track Packs.")
    track_sub = p_track.add_subparsers(dest="track_cmd", required=True)
    p_list = track_sub.add_parser("list", help="List available tracks.")
    p_list.add_argument("--section", default=None)
    p_list.add_argument("--mode", default=None, choices=("track", "challenge"))
    p_list.add_argument("--os", dest="os_id", default=None)
    p_list.add_argument("--json", action="store_true", dest="as_json")
    p_show = track_sub.add_parser("show", help="Show detailed levels for a track.")
    p_show.add_argument("track_id")
    p_imp = track_sub.add_parser("import", help="Safely import a Track Pack from Git or local path.")
    p_imp.add_argument("source")

    p_up = sub.add_parser("up", help="Start or dry-run a track VM or system container.")
    p_up.add_argument("track_id")
    p_up.add_argument("--os", dest="os_id", required=True)
    p_up.add_argument("--dry-run", action="store_true")
    p_up.add_argument("--ram", type=int, default=1024)
    p_up.add_argument("--cpus", type=int, default=2)
    p_up.add_argument("--runtime", default=None, choices=("qemu", "bhyve", "vmm", "incus", "jail", "zone", "podman"))
    p_up.add_argument("--allow-system-containers", action="store_true")

    p_down = sub.add_parser("down", help="Stop a running track VM or container.")
    p_down.add_argument("track_id")
    p_down.add_argument("--os", dest="os_id", required=True)
    p_down.add_argument("--runtime", default=None)

    p_reset = sub.add_parser("reset", help="Discard CoW overlay and recreate a track VM.")
    p_reset.add_argument("track_id")
    p_reset.add_argument("--os", dest="os_id", required=True)
    p_reset.add_argument("--dry-run", action="store_true")
    p_reset.add_argument("--runtime", default=None, choices=("qemu", "bhyve", "vmm", "incus", "jail", "zone", "podman"))
    p_reset.add_argument("--allow-system-containers", action="store_true")

    p_ab = sub.add_parser("attackbox", help="Manage the isolated AttackBox machine.")
    ab_sub = p_ab.add_subparsers(dest="attackbox_cmd", required=True)
    p_ab_up = ab_sub.add_parser("up", help="Start or dry-run the AttackBox.")
    p_ab_up.add_argument("--os", dest="os_id", default=None)
    p_ab_up.add_argument("--mode", default=None, choices=("vm", "container"))
    p_ab_up.add_argument("--dry-run", action="store_true")
    p_ab_up.add_argument("--ram", type=int, default=1024)
    p_ab_up.add_argument("--cpus", type=int, default=2)
    p_ab_up.add_argument("--allow-system-containers", action="store_true")
    ab_sub.add_parser("down", help="Stop the active AttackBox.")
    p_ab_st = ab_sub.add_parser("status", help="Show current AttackBox status.")
    p_ab_st.add_argument("--json", action="store_true", dest="as_json")

    p_status = sub.add_parser("status", help="Show local score, solves, and VM instances.")
    p_status.add_argument("--json", action="store_true", dest="as_json")

    p_sub = sub.add_parser("submit", help="Verify and record a dynamic flag submission.")
    p_sub.add_argument("track_id")
    p_sub.add_argument("--os", dest="os_id", required=True)
    p_sub.add_argument("--level", type=int, required=True)
    p_sub.add_argument("flag")

    p_ver = sub.add_parser("verify", help="Run a track automated solvability verifier.")
    p_ver.add_argument("track_id")
    p_ver.add_argument("--json", action="store_true", dest="as_json")

    p_web = sub.add_parser("web", help="Launch or manage the local Web UI strictly on 127.0.0.1.")
    p_web.add_argument("--port", type=int, default=DEFAULT_WEB_PORT)
    p_web.add_argument("--bg", action="store_true", help="Run Web UI in background without holding the terminal.")
    p_web.add_argument("--open", action="store_true", dest="open_browser", help="Open Web UI in default browser.")
    p_web.add_argument("--no-open", "--no-browser", action="store_true", dest="no_open", help="Do not open browser automatically.")
    p_web.add_argument("--status", action="store_true", help="Check background Web UI status.")
    p_web.add_argument("--stop", action="store_true", help="Stop background Web UI server.")
    p_web.add_argument("--restart", action="store_true", help="Restart background Web UI server.")
    p_web.add_argument("--json", action="store_true", dest="as_json")
    p_web.add_argument("--_serve-bg", action="store_true", dest="serve_bg", help=argparse.SUPPRESS)

    p_play = sub.add_parser("play", help="Launch or manage PolyCTF Web UI in background.")
    p_play.add_argument("--port", type=int, default=DEFAULT_WEB_PORT)
    p_play.add_argument("--no-open", "--no-browser", action="store_true", dest="no_open")
    p_play.add_argument("--status", action="store_true", help="Check background Web UI status.")
    p_play.add_argument("--stop", action="store_true", help="Stop background Web UI server.")
    p_play.add_argument("--restart", action="store_true", help="Restart background Web UI server.")
    p_play.add_argument("--json", action="store_true", dest="as_json")

    p_clean = sub.add_parser("clean", help="Remove logs, temp artifacts, and caches (preserves progress).")
    p_clean.add_argument("--json", action="store_true", dest="as_json")

    p_distclean = sub.add_parser(
        "distclean", help="Completely wipe POLYCTF_STATE_DIR and caches (irreversible)."
    )
    p_distclean.add_argument("--yes", "--force", action="store_true", dest="yes", help="Skip confirmation prompt.")
    p_distclean.add_argument("--json", action="store_true", dest="as_json")
    return parser


def _print_json(payload: object) -> None:
    print(json.dumps(payload, indent=2, ensure_ascii=False))


def main(argv: Sequence[str] | None = None) -> int:
    """Execute the PolyCTF CLI and return a POSIX exit status."""
    parser = build_parser()
    args = parser.parse_args(argv)
    engine = PolyCTFEngine()

    try:
        if args.command == "doctor":
            info = engine.run_doctor()
            if args.as_json:
                _print_json(info)
            else:
                print(f"PolyCTF Doctor (Python {info['python']} on {info['platform']}/{info['arch']})")
                print(f"  Host OS     : {info.get('host_os', 'unknown')}")
                cpu_isa = info.get("cpu_isa") or {}
                if cpu_isa:
                    print(f"  CPU ISA     : {cpu_isa.get('isa_level', 'unknown')} ({cpu_isa.get('arch', 'unknown')})")
                print(f"  VM driver   : {info.get('vm_driver', 'unknown')} ({'READY' if info.get('ready') else 'MISSING'})")
                if info.get("vm_runtime") == "qemu":
                    print(f"  QEMU x86_64 : {'OK' if info['qemu_system_x86_64'] else 'MISSING'}")
                    print(f"  qemu-img    : {'OK' if info['qemu_img'] else 'MISSING'}")
                print(f"  ISO builder : {info['iso_builder']}")
                print(f"  Accelerator : {info['accel']} (cpu={info['cpu_model']})")
                print(f"  Data dir    : {info['data_dir']}")
                for note in info["notes"]:
                    print(f"  Note        : {note}")
            return 0

        if args.command == "catalog":
            payload = engine.get_catalog()
            _print_json(payload)
            return 0

        if args.command == "compare":
            os_ids = [o.strip() for o in args.os_csv.split(",") if o.strip()] if args.os_csv else None
            _print_json(engine.compare_track(args.track_id, os_ids=os_ids))
            return 0

        if args.command == "track":
            if args.track_cmd == "list":
                tracks = engine.list_tracks(section=args.section, os_id=args.os_id, mode=args.mode)
                if args.as_json:
                    _print_json([t.to_dict() for t in tracks])
                else:
                    for trk in tracks:
                        oses = ", ".join(trk.supported_oses)
                        print(f"{trk.track_id:18s} | {trk.section:11s} | {trk.codename} ({len(trk.levels)} levels) [{oses}]")
                return 0
            if args.track_cmd == "show":
                _print_json(engine.get_track(args.track_id).to_dict())
                return 0
            if args.track_cmd == "import":
                spec = engine.import_track(args.source)
                print(f"Imported track {spec.track_id!r} ({spec.codename})")
                return 0

        if args.command == "up":
            res = engine.up_vm(
                args.track_id,
                args.os_id,
                dry_run=args.dry_run,
                ram_mb=args.ram,
                cpus=args.cpus,
                runtime=args.runtime,
                allow_system_containers=args.allow_system_containers,
            )
            _print_json(res)
            return 0

        if args.command == "down":
            _print_json(engine.down_vm(args.track_id, args.os_id, runtime=args.runtime))
            return 0

        if args.command == "reset":
            _print_json(
                engine.reset_vm(
                    args.track_id,
                    args.os_id,
                    dry_run=args.dry_run,
                    runtime=args.runtime,
                    allow_system_containers=args.allow_system_containers,
                )
            )
            return 0

        if args.command == "attackbox":
            if args.attackbox_cmd == "up":
                from polyctf.core.attackbox import default_attackbox_plan
                from polyctf.core.containers import detect_container_host

                def_mode, def_os = default_attackbox_plan(detect_container_host())
                chosen_mode = args.mode or def_mode
                allow_ct = bool(args.allow_system_containers or (args.mode is None and chosen_mode == "container"))
                res = engine.attackbox_up(
                    os_id=args.os_id or def_os,
                    mode=chosen_mode,
                    dry_run=args.dry_run,
                    ram_mb=args.ram,
                    cpus=args.cpus,
                    allow_system_containers=allow_ct,
                )
                _print_json(res)
                return 0
            if args.attackbox_cmd == "down":
                _print_json(engine.attackbox_down())
                return 0
            if args.attackbox_cmd == "status":
                _print_json(engine.attackbox_status())
                return 0

        if args.command == "status":
            snap = engine.state_snapshot()
            if args.as_json:
                _print_json(snap)
            else:
                print(f"Score: {snap['score']} pts | Solves: {len(snap['solves'])} | Instances: {len(snap['instances'])}")
                for inst in snap["instances"]:
                    print(f"  - {inst['instance_id']}: {inst['status']} ports={inst['ports']}")
            return 0

        if args.command == "submit":
            res = engine.submit_flag(args.track_id, args.os_id, args.level, args.flag)
            _print_json(res)
            return 0 if res["valid"] else 1

        if args.command == "verify":
            res = engine.verify_track(args.track_id)
            if args.as_json:
                _print_json(res)
            else:
                status_lbl = "PASS" if res["passed"] else "FAIL"
                print(f"[{status_lbl}] verify {res['track_id']} ({res.get('verifier', 'none')})")
                if res["stdout"].strip():
                    print(res["stdout"].strip())
                if res["stderr"].strip():
                    print(res["stderr"].strip(), file=sys.stderr)
            return 0 if res["passed"] else 1

        if args.command == "play":
            if args.status:
                st = web_status()
                if args.as_json:
                    _print_json(st)
                elif st.get("running"):
                    print(f"[RUNNING] {st['url']} (PID {st.get('pid')}, v{st.get('version')})")
                else:
                    print(f"[{str(st.get('status', 'stopped')).upper()}] PolyCTF não está rodando.")
                return 0
            if args.stop:
                res = stop_web_daemon()
                if args.as_json:
                    _print_json(res)
                else:
                    print("PolyCTF encerrado." if res.get("stopped") else "PolyCTF já estava parado.")
                return 0
            if args.restart:
                stop_web_daemon()
            res = start_web_daemon(port=args.port, open_browser=not args.no_open)
            if args.as_json:
                _print_json(res)
            else:
                tag = "já ativo" if res.get("reused") else "iniciado em segundo plano"
                print(f"PolyCTF {tag}: {res['url']} (PID {res.get('pid')})")
                print("Use o botão Sair no menu ou 'polyctf play --stop' para encerrar.")
            return 0

        if args.command == "web":
            if args.status:
                st = web_status()
                if args.as_json:
                    _print_json(st)
                elif st.get("running"):
                    print(f"[RUNNING] {st['url']} (PID {st.get('pid')}, v{st.get('version')})")
                else:
                    print(f"[{str(st.get('status', 'stopped')).upper()}] PolyCTF Web UI não está rodando.")
                return 0
            if args.stop:
                res = stop_web_daemon()
                if args.as_json:
                    _print_json(res)
                else:
                    print("PolyCTF Web UI encerrado.")
                return 0
            if args.restart:
                stop_web_daemon()
                res = start_web_daemon(port=args.port, open_browser=not args.no_open)
                if args.as_json:
                    _print_json(res)
                else:
                    print(f"PolyCTF reiniciado: {res['url']} (PID {res.get('pid')})")
                return 0
            if args.serve_bg:
                run_web_server(engine=engine, port=args.port, record_state=True, open_browser=False)
                return 0
            if args.bg:
                res = start_web_daemon(port=args.port, open_browser=args.open_browser and not args.no_open)
                if args.as_json:
                    _print_json(res)
                else:
                    tag = "já ativo" if res.get("reused") else "iniciado em segundo plano"
                    print(f"PolyCTF {tag}: {res['url']} (PID {res.get('pid')})")
                return 0
            run_web_server(
                engine=engine,
                port=args.port,
                record_state=True,
                open_browser=args.open_browser and not args.no_open,
            )
            return 0

        if args.command == "clean":
            from polyctf.web.daemon import log_file_path

            res = engine.clean(runtime_log=log_file_path())
            if args.as_json:
                _print_json(res)
            else:
                print(
                    f"Clean concluído: {len(res['removed_paths'])} item(ns) removido(s), "
                    f"{res['bytes_freed']} bytes liberados."
                )
            return 0

        if args.command == "distclean":
            if not args.yes:
                prompt = (
                    f"Isso apagará TODO o estado ({engine.state_dir}) e caches ({engine.cache_dir}). "
                    "Continuar? [s/N]: "
                )
                try:
                    answer = input(prompt).strip().lower()
                except EOFError:
                    answer = ""
                if answer not in ("s", "sim", "y", "yes"):
                    print("Operação cancelada.", file=sys.stderr)
                    return 1
            res = engine.distclean()
            if args.as_json:
                _print_json(res)
            else:
                print(
                    f"Distclean concluído: {len(res['removed_paths'])} diretório(s) removido(s), "
                    f"{res['bytes_freed']} bytes liberados."
                )
            return 0
    except (PolyCTFSecurityError, KeyError, FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 0
