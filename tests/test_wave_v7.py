"""Wave v7 invariant tests: zero-TCG, FreeBSD runtimes, os_health, pinning, and clean naming."""

from __future__ import annotations

import json
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

from polyctf.core import catalog, containers, hypervisor, images, state
from polyctf.web.server import create_web_server


class TestWaveV7Invariants(unittest.TestCase):
    """Verify architectural invariants introduced across Waves v6 and v7."""

    def test_zero_tcg_in_all_host_specs(self) -> None:
        self.assertEqual(
            set(containers.HOST_SPECS.keys()),
            {"linux", "freebsd", "openbsd", "netbsd", "illumos", "windows", "darwin"},
        )
        for host, spec in containers.HOST_SPECS.items():
            self.assertNotIn("qemu", spec.runtimes, f"TCG runtime leaked in {host}")

    def test_freebsd_includes_linuxulator_and_dockerbox(self) -> None:
        fb = containers.HOST_SPECS["freebsd"]
        for rt in ("bhyve", "bastille", "jail", "linuxulator", "podman", "ocijail", "dockerbox"):
            self.assertIn(rt, fb.runtimes, rt)

    def test_os_health_persistence_and_doctor_consolidation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = state.StateStore(Path(tmp) / "state.db")
            store.record_os_health("debian", "error", "download_failed", "HTTP 404")
            store.record_os_health("alpine", "ok", "", "")
            saved = store.get_os_health()
            self.assertEqual(saved["debian"]["status"], "error")
            self.assertEqual(saved["debian"]["reason"], "download_failed")
            self.assertEqual(saved["alpine"]["status"], "ok")

            consolidated = hypervisor.build_os_health("x86-64-v2", saved)
            self.assertEqual(len(consolidated), len(catalog.ALL_OS_IDS))
            self.assertEqual(consolidated["rocky"]["status"], "unsupported_isa")
            self.assertEqual(consolidated["almalinux"]["status"], "unsupported_isa")
            self.assertEqual(consolidated["oraclelinux"]["status"], "unsupported_isa")
            self.assertEqual(consolidated["debian"]["status"], "error")
            self.assertEqual(consolidated["alpine"]["status"], "ok")

    def test_first_class_policies_and_image_pinning(self) -> None:
        self.assertEqual(set(images.LATEST_RESOLUTION_POLICIES.keys()), set(catalog.ALL_OS_IDS))
        base = images.ImageSpec(
            os_id="almalinux",
            display_name="AlmaLinux",
            discovery_url="https://repo.almalinux.org/almalinux/",
            url="https://repo.almalinux.org/almalinux/10/cloud/x86_64/images/AlmaLinux-10-GenericCloud-latest.x86_64.qcow2",
            checksum_url="",
            checksum_algo="sha256",
            filename="AlmaLinux-10-GenericCloud-latest.x86_64.qcow2",
            compressed_ext="",
            uefi_required=False,
            cloudinit_impl="cloud-init",
            default_user="almalinux",
            hardcore=False,
            resolved_version="10",
        )
        pinned = images.apply_image_pin(
            base,
            version="10.1",
            kernel="6.12.0-55.el10",
            isa_variant="x86_64_v2",
        )
        self.assertEqual(pinned.resolved_version, "10.1")
        self.assertEqual(pinned.pin_kernel, "6.12.0-55.el10")
        self.assertEqual(pinned.isa_variant, "x86_64_v2")

    def test_zero_legacy_oneshot_naming_in_repo(self) -> None:
        root = Path(__file__).resolve().parent.parent
        legacy_dir = root / ".agents" / "skills" / "polyctf-oneshot-author"
        self.assertFalse(legacy_dir.exists(), "Legacy skill directory still exists")
        for sub in ("polyctf", "tracks", ".agents"):
            for path in (root / sub).rglob("*"):
                if not path.is_file() or "__pycache__" in path.parts:
                    continue
                if path.suffix in {".pyc", ".webp", ".png", ".jpg", ".svg"}:
                    continue
                txt = path.read_text(encoding="utf-8", errors="ignore").lower()
                self.assertNotIn("oneshot", txt, f"Legacy term in {path}")
                self.assertNotIn("one-shot", txt, f"Legacy term in {path}")

    def test_all_five_os_family_articles_served_over_http(self) -> None:
        srv = create_web_server(None, 0, "127.0.0.1")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            for art_id in ("os_linux", "os_windows", "os_macos", "os_bsds", "os_illumos"):
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/academy/article/{art_id}") as r:
                    self.assertEqual(r.status, 200)
                    data = json.loads(r.read())
                    self.assertGreater(len(data.get("content", "")), 200, art_id)
        finally:
            srv.shutdown()
