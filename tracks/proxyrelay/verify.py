"""End-to-end verification for the ProxyRelay track."""

from __future__ import annotations

import json
import sys
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import app as target_app  # noqa: E402


def _get(url: str) -> tuple[int, str]:
    try:
        with urllib.request.urlopen(url, timeout=5) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="replace")


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        flag_dir = Path(tmp)
        want = "PROXY{verify_proxyrelay_ok}"
        (flag_dir / "proxyrelay_l1.flag").write_text(want + "\n", encoding="utf-8")
        srv = target_app.create_server(port=0, flag_dir=flag_dir)
        port = srv.server_address[1]
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{port}"
            bad = urllib.parse.quote("https://hooks.internal.local.evil.example/cb", safe="")
            st, body = _get(f"{base}/api/relay?url={bad}")
            assert st == 403 and want not in body, f"Negative guard failed: {st}"

            good = urllib.parse.quote("https://hooks.internal.local/webhook", safe="")
            st, body = _get(f"{base}/api/relay?url={good}")
            assert st == 200 and json.loads(body).get("flag") == want, "Positive check failed"
            print("PASS proxyrelay: L1 verified")
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
