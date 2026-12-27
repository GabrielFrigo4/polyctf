"""Wave v8 regression tests for runtime='any', HOST_SPECS order, achievements, and STATIC_FILES."""

from __future__ import annotations

import pathlib
import re
import tempfile
import unittest
from unittest.mock import patch

from polyctf.core.containers import HOST_SPECS, partition_runtimes_by_host
from polyctf.core.engine import PolyCTFEngine
from polyctf.core.security import PolyCTFSecurityError
from polyctf.core.tracks import load_track
from polyctf.web.server import STATIC_FILES


ROOT = pathlib.Path(__file__).resolve().parents[1]


class TestWaveV8Invariants(unittest.TestCase):
    """Guarantees Wave v8 fixes stay intact across hosts and UI updates."""

    def test_every_index_html_asset_is_in_static_files(self) -> None:
        html = (ROOT / "polyctf" / "web" / "static" / "index.html").read_text(encoding="utf-8")
        assets = re.findall(r'(?:src|href)="/([^"]+\.(?:js|css|svg))"', html)
        missing = [a for a in assets if a not in STATIC_FILES]
        self.assertEqual(missing, [], f"Missing from STATIC_FILES: {missing}")
        self.assertIn("ui_almanac_data.js", STATIC_FILES)

    def test_runtime_any_on_freebsd_resolves_to_bhyve_for_all_sandbox_oses(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            engine = PolyCTFEngine(data_dir=pathlib.Path(tmp))
            with patch("sys.platform", "freebsd15"):
                for os_name in ("debian", "alpine", "freebsd", "openbsd"):
                    res = engine.up_vm("sandbox-express", os_name, dry_run=True)
                    self.assertEqual(res.get("runtime"), "bhyve", f"Unexpected runtime for {os_name}: {res}")
                    engine.down_vm("sandbox-express", os_name)

    def test_container_guard_rejects_any_runtime(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            engine = PolyCTFEngine(data_dir=pathlib.Path(tmp))
            with self.assertRaises(PolyCTFSecurityError):
                engine._up_container("sandbox-express", "alpine", "any", dry_run=True, allow_system_containers=True)

    def test_host_specs_ordered_hardware_native_to_soft(self) -> None:
        expected = {
            "linux": ("kvm", "qemu-kvm", "incus", "podman", "docker"),
            "freebsd": ("bhyve", "linuxulator", "jail", "bastille", "ocijail", "podman", "dockerbox"),
            "openbsd": ("vmm",),
            "netbsd": ("nvmm", "qemu-nvmm"),
            "illumos": ("bhyve", "zoneadm", "zadm", "lx"),
            "windows": ("whpx", "qemu-whpx", "hyperv", "wsl", "wslc", "podman", "docker"),
            "darwin": ("hvf", "qemu-hvf", "vfkit", "podman", "docker"),
        }
        for host, order in expected.items():
            self.assertEqual(HOST_SPECS[host].runtimes, order)
        shuffled = {k: {"available": False} for k in reversed(expected["freebsd"])}
        host_map, _ = partition_runtimes_by_host(shuffled, "freebsd")
        self.assertEqual(tuple(host_map.keys()), expected["freebsd"])

    def test_declarative_achievements_parsed_in_sandbox_tracks(self) -> None:
        exp = load_track(ROOT / "tracks" / "sandbox-express")
        op = load_track(ROOT / "tracks" / "sandbox-operacional")
        self.assertGreaterEqual(len(exp.achievements), 1)
        self.assertGreaterEqual(len(op.achievements), 2)
        self.assertTrue(all(a.id and a.title for a in exp.achievements + op.achievements))

    def test_single_source_of_truth_version(self) -> None:
        from polyctf import __version__
        ver = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        self.assertEqual(ver, "1.0.0-dev")
        self.assertEqual(__version__, ver)
        pyproj = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('dynamic = ["version"]', pyproj)
        self.assertIn('version = { file = ["VERSION"] }', pyproj)
        self.assertNotIn('version = "1.0.0-dev"', pyproj)
        site_html = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("1.0.0-dev", site_html)
        self.assertIn("archive/refs/heads/main.zip", site_html)

    def test_play_cli_supports_lifecycle_flags(self) -> None:
        from polyctf.cli import build_parser
        parser = build_parser()
        for argv, attr in (
            (["play", "--stop"], "stop"),
            (["play", "--status"], "status"),
            (["play", "--restart"], "restart"),
            (["play", "--no-browser"], "no_open"),
        ):
            parsed = parser.parse_args(argv)
            self.assertTrue(getattr(parsed, attr))


if __name__ == "__main__":
    unittest.main()
