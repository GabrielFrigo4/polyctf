"""End-to-end verifier for padaria-qr."""

from __future__ import annotations

import json
import re
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "app"))
import server as target_app  # noqa: E402


def main() -> int:
    expected = "POLYCTF{verify_padaria_qr_dynamic}"
    with tempfile.TemporaryDirectory() as tmp:
        flag_dir = Path(tmp)
        (flag_dir / "flag1.txt").write_text(expected + "\n", encoding="utf-8")

        srv = target_app.create_server(port=0, flag_dir=flag_dir)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            base = f"http://127.0.0.1:{port}"
            try:
                urllib.request.urlopen(f"{base}/rest/v1/orders", timeout=5)
                raise AssertionError("Expected 401 without X-Api-Key")
            except urllib.error.HTTPError as exc:
                assert exc.code == 401
                assert expected not in exc.read().decode("utf-8", errors="replace")

            cfg = urllib.request.urlopen(f"{base}/config.js", timeout=5).read().decode("utf-8")
            m = re.search(r'PUBLIC_ANON_KEY:\s*"([^"]+)"', cfg)
            assert m, "PUBLIC_ANON_KEY not found in /config.js"
            req = urllib.request.Request(
                f"{base}/rest/v1/orders",
                headers={"X-Api-Key": m.group(1)},
            )
            data = json.loads(urllib.request.urlopen(req, timeout=5).read().decode("utf-8"))
            assert any(row.get("internal_note") == expected for row in data)
            print("PASS padaria-qr: negative guard and RLS bypass verified")
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
