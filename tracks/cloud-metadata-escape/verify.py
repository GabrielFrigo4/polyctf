"""End-to-end verification for the Cloud Metadata track."""

from __future__ import annotations

import json
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import app as target_app  # noqa: E402


def _get(url: str, headers: dict[str, str] | None = None) -> tuple[int, str]:
    req = urllib.request.Request(url, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="replace")


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        flag_dir = Path(tmp)
        flags = {
            "cloud_meta_l1.flag": "CLOUDMETA{verify_l1_ok}",
            "cloud_meta_l2.flag": "CLOUDMETA{verify_l2_ok}",
            "cloud_meta_l3.flag": "CLOUDMETA{verify_l3_ok}",
        }
        for name, val in flags.items():
            (flag_dir / name).write_text(val + "\n", encoding="utf-8")
        srv = target_app.create_server(port=0, flag_dir=flag_dir)
        port = srv.server_address[1]
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{port}"
            st, body = _get(f"{base}/latest/meta-data/role")
            assert st == 403 and flags["cloud_meta_l1.flag"] not in body
            st, body = _get(f"{base}/latest/meta-data/role", headers={"X-Metadata-Token": "imds-v2-audit-session"})
            assert st == 200 and json.loads(body).get("flag") == flags["cloud_meta_l1.flag"]

            st, body = _get(f"{base}/api/bucket/object?key=bad&object=other")
            assert st == 401 and flags["cloud_meta_l2.flag"] not in body
            st, body = _get(f"{base}/api/bucket/object?key=readonly-bucket-audit&object=audit/policy.json")
            assert st == 200 and json.loads(body).get("flag") == flags["cloud_meta_l2.flag"]

            st, body = _get(f"{base}/api/container/inspect")
            assert st == 403 and flags["cloud_meta_l3.flag"] not in body
            st, body = _get(f"{base}/api/container/inspect", headers={"X-Socket-Scope": "container-inspect-ro"})
            assert st == 200 and json.loads(body).get("flag") == flags["cloud_meta_l3.flag"]
            print("PASS cloud-metadata-escape: L1-L3 verified")
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
