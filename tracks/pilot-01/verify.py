"""Dynamic E2E verifier for pilot-01 (Operation Meridian)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path

TRACK_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TRACK_DIR / "level1_web"))

import app as web_app  # noqa: E402


def _verify_level1(flag_dir: Path, flag1: str) -> None:
    db_path = flag_dir / "meridian.db"
    old_env = os.environ.get("POLYCTF_FLAG_DIR")
    os.environ["POLYCTF_FLAG_DIR"] = str(flag_dir)
    srv = web_app.MeridianWebServer(port=0, db_path=db_path)
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{port}"
        with urllib.request.urlopen(f"{base}/tickets", timeout=5) as resp:
            assert resp.status == 200
            listing = resp.read().decode("utf-8")
            assert flag1 not in listing
            assert "Internal Meridian audit token" not in listing

        try:
            urllib.request.urlopen(f"{base}/admin/export", timeout=5)
            raise AssertionError("Expected 403 on /admin/export without role header")
        except urllib.error.HTTPError as exc:
            assert exc.code == 403
            err_body = exc.read().decode("utf-8", errors="replace")
            assert flag1 not in err_body

        with urllib.request.urlopen(f"{base}/tickets?id=3", timeout=5) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert any(t.get("owner") == "admin" for t in data.get("tickets", []))

        req = urllib.request.Request(
            f"{base}/admin/export",
            headers={"X-Meridian-Role": "auditor"},
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            assert resp.status == 200
            payload = json.loads(resp.read().decode("utf-8"))
            assert payload.get("flag") == flag1
    finally:
        srv.shutdown()
        srv.server_close()
        if old_env is None:
            os.environ.pop("POLYCTF_FLAG_DIR", None)
        else:
            os.environ["POLYCTF_FLAG_DIR"] = old_env


def _verify_level2() -> None:
    host_dir = TRACK_DIR / "level2_host"
    scripts = sorted(host_dir.glob("provision_*.sh"))
    assert len(scripts) >= 7, f"Expected 7 OS provisioning scripts, found {len(scripts)}"
    for s in scripts:
        assert s.read_text(encoding="utf-8").strip(), f"Empty script: {s.name}"


def _verify_level3(flag_dir: Path, flag3: str) -> str:
    svc_c = TRACK_DIR / "level3_bin" / "meridian_svc.c"
    assert svc_c.is_file() and "main(" in svc_c.read_text(encoding="utf-8")
    cc = shutil.which("cc")
    if not cc:
        return "skipped (no cc)"
    bin_path = flag_dir / "meridian_svc"
    compile_res = subprocess.run(
        [cc, "-O2", "-Wall", "-Wextra", str(svc_c), "-o", str(bin_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert compile_res.returncode == 0, f"Compile failed: {compile_res.stderr}"
    env = os.environ.copy()
    env["POLYCTF_FLAG_DIR"] = str(flag_dir)

    prof = subprocess.run([str(bin_path), "--profile"], capture_output=True, text=True, env=env, check=False)
    assert prof.returncode == 0 and "profile=" in prof.stdout

    bad = subprocess.run([str(bin_path), "WRONG-TOKEN"], capture_output=True, text=True, env=env, check=False)
    assert bad.returncode != 0
    assert flag3 not in bad.stdout and flag3 not in bad.stderr

    good = subprocess.run([str(bin_path), "MERIDIAN-AUDIT-2026"], capture_output=True, text=True, env=env, check=False)
    assert good.returncode == 0
    assert good.stdout.strip() == flag3
    return "compiled+verified"


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        flag_dir = Path(tmp)
        flag1 = "POLYCTF{verify-pilot01-l1-dynamic}"
        flag3 = "POLYCTF{verify-pilot01-l3-dynamic}"
        (flag_dir / "flag1.txt").write_text(flag1 + "\n", encoding="utf-8")
        (flag_dir / "flag3.txt").write_text(flag3 + "\n", encoding="utf-8")

        _verify_level1(flag_dir, flag1)
        _verify_level2()
        l3_status = _verify_level3(flag_dir, flag3)
        print(f"PASS pilot-01: L1 web E2E, L2 host scripts, L3 binary {l3_status}")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
