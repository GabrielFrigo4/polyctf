"""End-to-end verification for vaultscope."""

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


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        flag_dir = Path(tmp)
        expected = "VAULT{verify_vaultscope_dynamic}"
        (flag_dir / "audit_receipt.txt").write_text(expected + "\n", encoding="utf-8")

        srv = target_app.create_server(port=0, flag_dir=flag_dir)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            base = f"http://127.0.0.1:{port}"
            try:
                urllib.request.urlopen(f"{base}/api/reports/900", timeout=5)
                raise AssertionError("Expected 404 for acme reading report 900")
            except urllib.error.HTTPError as exc:
                assert exc.code == 404
                assert expected not in exc.read().decode("utf-8", errors="replace")

            with urllib.request.urlopen(f"{base}/api/reports/101", timeout=5) as resp:
                own = json.loads(resp.read().decode("utf-8"))
                assert "receipt" not in own
                assert expected not in json.dumps(own)

            req = urllib.request.Request(
                f"{base}/api/reports/900",
                headers={"X-Tenant-Id": "audit-core"},
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                assert data.get("receipt") == expected

            print("PASS vaultscope: negative guards and tenant-boundary exploit verified")
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
