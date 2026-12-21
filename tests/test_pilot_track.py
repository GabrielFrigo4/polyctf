"""Tests for the built-in pilot-01 Operation Meridian track assets."""

from __future__ import annotations

import http.client
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path

from polyctf.core.tracks import builtin_tracks_dir, load_track


class TestPilotTrack(unittest.TestCase):
    """Validate pilot-01 manifest, level 1 web app, level 2 POSIX scripts, and level 3 C11."""

    def test_pilot_manifest_has_three_levels_and_three_oses(self) -> None:
        """pilot-01 declares Debian 64, FreeBSD, OpenBSD and 3 distinct levels."""
        track = load_track(builtin_tracks_dir() / "pilot-01")
        self.assertEqual(track.track_id, "pilot-01")
        self.assertEqual(track.supported_oses, ("debian64", "freebsd", "openbsd"))
        self.assertEqual([lvl.number for lvl in track.levels], [1, 2, 3])

    def test_level1_web_app_serves_tickets_and_export(self) -> None:
        """level1_web/app.py binds 127.0.0.1 and reads flag1.txt from POLYCTF_FLAG_DIR."""
        app_path = builtin_tracks_dir() / "pilot-01" / "level1_web" / "app.py"
        spec = importlib.util.spec_from_file_location("meridian_l1", app_path)
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        with tempfile.TemporaryDirectory() as tmp:
            flag_dir = Path(tmp)
            (flag_dir / "flag1.txt").write_text("POLYCTF{testflag1}\n", encoding="utf-8")
            prev = os.environ.get("POLYCTF_FLAG_DIR")
            os.environ["POLYCTF_FLAG_DIR"] = str(flag_dir)
            srv = mod.MeridianWebServer(port=0, db_path=flag_dir / "t.db")
            port = srv.server_address[1]
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                conn.request("GET", "/tickets")
                resp = conn.getresponse()
                self.assertEqual(resp.status, 200)
                data = json.loads(resp.read())
                self.assertEqual(len(data["tickets"]), 2)

                conn.request("GET", "/admin/export")
                self.assertEqual(conn.getresponse().status, 403)

                conn.request("GET", "/admin/export", headers={"X-Meridian-Role": "auditor"})
                exp = conn.getresponse()
                self.assertEqual(exp.status, 200)
                self.assertEqual(json.loads(exp.read())["flag"], "POLYCTF{testflag1}")
                conn.close()
            finally:
                srv.shutdown()
                srv.server_close()
                t.join(timeout=2)
                if prev is None:
                    os.environ.pop("POLYCTF_FLAG_DIR", None)
                else:
                    os.environ["POLYCTF_FLAG_DIR"] = prev

    def test_level2_posix_scripts_syntax(self) -> None:
        """All three multi-OS provisioning scripts pass POSIX sh -n syntax checks."""
        host_dir = builtin_tracks_dir() / "pilot-01" / "level2_host"
        for name in ("provision_debian.sh", "provision_freebsd.sh", "provision_openbsd.sh"):
            res = subprocess.run(["sh", "-n", str(host_dir / name)], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, msg=res.stderr)

    def test_level3_c11_compiles_and_verifies_token(self) -> None:
        """meridian_svc.c compiles cleanly under C11 and prints flag3.txt on valid token."""
        if not shutil.which("cc"):
            self.skipTest("C compiler not installed")
        src = builtin_tracks_dir() / "pilot-01" / "level3_bin" / "meridian_svc.c"
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            bin_path = tmp_dir / "meridian_svc"
            comp = subprocess.run(
                ["cc", "-std=c11", "-O0", "-Wall", "-Wextra", "-o", str(bin_path), str(src)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(comp.returncode, 0, msg=comp.stderr)
            (tmp_dir / "flag3.txt").write_text("POLYCTF{testflag3}\n", encoding="utf-8")
            env = os.environ.copy()
            env["POLYCTF_FLAG_DIR"] = str(tmp_dir)
            ok = subprocess.run([str(bin_path), "MERIDIAN-AUDIT-2026"], env=env, capture_output=True, text=True)
            self.assertEqual(ok.returncode, 0)
            self.assertEqual(ok.stdout.strip(), "POLYCTF{testflag3}")


if __name__ == "__main__":
    unittest.main()
