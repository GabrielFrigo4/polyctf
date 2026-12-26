"""End-to-end verification for ledgermind."""

from __future__ import annotations

import json
import sys
import tempfile
import threading
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import app as target_app  # noqa: E402


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        flag_dir = Path(tmp)
        expected = "LEDGER{verify_ledgermind_dynamic}"
        (flag_dir / "audit_receipt.txt").write_text(expected + "\n", encoding="utf-8")

        srv = target_app.run_server(port=0, flag_dir=flag_dir)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            base = f"http://127.0.0.1:{port}"
            with urllib.request.urlopen(f"{base}/api/metrics?plan=pro", timeout=5) as resp:
                normal = json.loads(resp.read().decode("utf-8"))
                assert expected not in json.dumps(normal)

            payload = "' UNION SELECT record_key, record_value FROM internal_audit--"
            url = f"{base}/api/metrics?plan={urllib.parse.quote(payload)}"
            with urllib.request.urlopen(url, timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                assert any(expected in str(row) for row in data.get("rows", []))

            print("PASS ledgermind: negative guard and SQLi UNION exploit verified")
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
