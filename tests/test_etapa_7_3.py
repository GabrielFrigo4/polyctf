"""Tests for PolyCTF Etapa 7.3: declarative package protocol, [infra] taxonomy, OS roles, and Sandbox/Tutorial packs."""

from __future__ import annotations

import json
import tarfile
import tempfile
import threading
import unittest
import urllib.request
import zipfile
from pathlib import Path

from polyctf.core.catalog import (
    CONTENT_CLASSES,
    DIFFICULTY_LABELS,
    INFRA_TAXONOMY,
    OS_ROLE_CATALOG,
    RUNTIME_TAXONOMY,
)
from polyctf.core.engine import PolyCTFEngine
from polyctf.core.importer import import_declarative_package
from polyctf.core.security import PolyCTFSecurityError
from polyctf.core.tracks import discover_tracks, read_track_intro
from polyctf.web.server import create_web_server


class Etapa73TaxonomyAndPacksTests(unittest.TestCase):
    def test_os_role_catalog_and_runtimes(self) -> None:
        self.assertIn("devuan", OS_ROLE_CATALOG["global"])
        self.assertIn("alpine", OS_ROLE_CATALOG["global"])
        self.assertEqual(OS_ROLE_CATALOG["attackbox_only"], ("kali",))
        for target_os in ("amazonlinux", "oraclelinux", "azurelinux", "flatcar", "talos"):
            self.assertIn(target_os, OS_ROLE_CATALOG["target_only"])
        for rt in ("any", "vm", "container", "incus", "lxc", "podman", "docker", "jail", "jail-linux", "zone", "zone-lx"):
            self.assertIn(rt, RUNTIME_TAXONOMY)
        self.assertEqual(set(DIFFICULTY_LABELS.keys()), {"sandbox", "tutorial", "easy", "medium", "hard"})
        self.assertEqual(CONTENT_CLASSES, ("evergreen", "classico", "historico"))
        self.assertIn("cloud", INFRA_TAXONOMY["hosting"])
        self.assertIn("ia-generativa", INFRA_TAXONOMY["craft"])
        self.assertIn("efemero", INFRA_TAXONOMY["lifecycle"])
        self.assertIn("stack_family", INFRA_TAXONOMY)

    def test_starter_packs_discovered_with_infra_and_intro(self) -> None:
        tracks = discover_tracks()
        self.assertIn("sandbox-operacional", tracks)
        self.assertIn("sandbox-express", tracks)
        self.assertIn("padaria-qr", tracks)
        padaria = tracks["padaria-qr"]
        self.assertEqual(padaria.difficulty, "tutorial")
        self.assertEqual(padaria.hosting, "cloud")
        self.assertEqual(padaria.craft, "ia-generativa")
        self.assertEqual(padaria.lifecycle, "efemero")
        self.assertEqual(padaria.target_os, "amazonlinux:2023")
        self.assertIn("Padaria do Zé", read_track_intro(padaria))

    def test_safe_declarative_importer_zip_tar_and_rejects_traversal(self) -> None:
        src_folder = discover_tracks()["sandbox-express"].root_dir
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            pkg_zip = tmp_path / "sandbox-express.polyctf.zip"
            with zipfile.ZipFile(pkg_zip, "w") as zf:
                for name in ("track.toml", "intro.md", "dossier.md", "almanac.md", "writeup.md"):
                    zf.write(src_folder / name, f"sandbox-express/{name}")
            spec = import_declarative_package(pkg_zip, tmp_path / "dest_zip")
            self.assertEqual(spec.track_id, "sandbox-express")
            self.assertEqual(spec.difficulty, "sandbox")

            pkg_tar = tmp_path / "sandbox-express.tar.gz"
            with tarfile.open(pkg_tar, "w:gz") as tf:
                for name in ("track.toml", "intro.md"):
                    tf.add(src_folder / name, arcname=f"sandbox-express/{name}")
            spec2 = import_declarative_package(pkg_tar, tmp_path / "dest_tar")
            self.assertEqual(spec2.track_id, "sandbox-express")

            bad_zip = tmp_path / "evil.polyctf.zip"
            with zipfile.ZipFile(bad_zip, "w") as zf:
                zf.writestr("../escape.txt", "nope")
            with self.assertRaises(PolyCTFSecurityError):
                import_declarative_package(bad_zip, tmp_path / "dest_bad")

            hook_zip = tmp_path / "hook.polyctf.zip"
            with zipfile.ZipFile(hook_zip, "w") as zf:
                zf.write(src_folder / "track.toml", "track.toml")
                zf.writestr("install_host.sh", "#!/bin/sh\necho pwned\n")
            with self.assertRaises(PolyCTFSecurityError):
                import_declarative_package(hook_zip, tmp_path / "dest_hook")

    def test_web_api_taxonomy_and_intro(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            eng = PolyCTFEngine(data_dir=Path(tmp))
            srv = create_web_server(eng, port=0)
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                base = f"http://127.0.0.1:{srv.bound_port}"
                tax = json.loads(urllib.request.urlopen(f"{base}/api/taxonomy", timeout=2).read())
                self.assertIn("azurelinux", tax["os_roles"]["target_only"])
                self.assertIn("jail-linux", tax["runtimes"])
                intro = json.loads(urllib.request.urlopen(f"{base}/api/tracks/sandbox-operacional/intro", timeout=2).read())
                self.assertIn("Trilha Sandbox", intro["content"])
            finally:
                srv.shutdown()
                srv.server_close()


if __name__ == "__main__":
    unittest.main()
