"""Command-line interface for PolyCTF."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from polyctf import __version__
from polyctf.core.engine import PolyCTFEngine
from polyctf.core.security import PolyCTFSecurityError
from polyctf.web.server import run_web_server


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level PolyCTF CLI argument parser."""
    parser = argparse.ArgumentParser(prog="polyctf", description="Offline multi-OS local CTF orchestrator.")
    parser.add_argument("--version", action="version", version=f"polyctf {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_doc = sub.add_parser("doctor", help="Check host hypervisor, QEMU, and tooling readiness.")
    p_doc.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output.")

    p_track = sub.add_parser("track", help="List, inspect, or import declarative Track Packs.")
    track_sub = p_track.add_subparsers(dest="track_cmd", required=True)
    track_sub.add_parser("list", help="List available tracks.")
    p_show = track_sub.add_parser("show", help="Show detailed levels for a track.")
    p_show.add_argument("track_id")
    p_imp = track_sub.add_parser("import", help="Safely import a Track Pack from Git or local path.")
    p_imp.add_argument("source")

    p_up = sub.add_parser("up", help="Start or dry-run a track VM for a specific OS.")
    p_up.add_argument("track_id")
    p_up.add_argument("--os", dest="os_id", required=True)
    p_up.add_argument("--dry-run", action="store_true")
    p_up.add_argument("--ram", type=int, default=1024)
    p_up.add_argument("--cpus", type=int, default=2)

    p_down = sub.add_parser("down", help="Stop a running track VM.")
    p_down.add_argument("track_id")
    p_down.add_argument("--os", dest="os_id", required=True)

    p_reset = sub.add_parser("reset", help="Discard CoW overlay and recreate a track VM.")
    p_reset.add_argument("track_id")
    p_reset.add_argument("--os", dest="os_id", required=True)
    p_reset.add_argument("--dry-run", action="store_true")

    p_status = sub.add_parser("status", help="Show local score, solves, and VM instances.")
    p_status.add_argument("--json", action="store_true", dest="as_json")

    p_sub = sub.add_parser("submit", help="Verify and record a dynamic flag submission.")
    p_sub.add_argument("track_id")
    p_sub.add_argument("--os", dest="os_id", required=True)
    p_sub.add_argument("--level", type=int, required=True)
    p_sub.add_argument("flag")

    p_web = sub.add_parser("web", help="Launch the local Web UI strictly on 127.0.0.1.")
    p_web.add_argument("--port", type=int, default=8787)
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
                print(f"  QEMU x86_64 : {'OK' if info['qemu_system_x86_64'] else 'MISSING'}")
                print(f"  qemu-img    : {'OK' if info['qemu_img'] else 'MISSING'}")
                print(f"  ISO builder : {info['iso_builder']}")
                print(f"  Accelerator : {info['accel']} (cpu={info['cpu_model']})")
                print(f"  Data dir    : {info['data_dir']}")
                for note in info["notes"]:
                    print(f"  Note        : {note}")
            return 0

        if args.command == "track":
            if args.track_cmd == "list":
                for trk in engine.list_tracks():
                    oses = ", ".join(trk.supported_oses)
                    print(f"{trk.track_id:12s} | {trk.codename} ({len(trk.levels)} levels) [{oses}]")
                return 0
            if args.track_cmd == "show":
                _print_json(engine.get_track(args.track_id).to_dict())
                return 0
            if args.track_cmd == "import":
                spec = engine.import_track(args.source)
                print(f"Imported track {spec.track_id!r} ({spec.codename})")
                return 0

        if args.command == "up":
            res = engine.up_vm(args.track_id, args.os_id, dry_run=args.dry_run, ram_mb=args.ram, cpus=args.cpus)
            _print_json(res)
            return 0

        if args.command == "down":
            _print_json(engine.down_vm(args.track_id, args.os_id))
            return 0

        if args.command == "reset":
            _print_json(engine.reset_vm(args.track_id, args.os_id, dry_run=args.dry_run))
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

        if args.command == "web":
            run_web_server(engine=engine, port=args.port)
            return 0
    except (PolyCTFSecurityError, KeyError, FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 0
