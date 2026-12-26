"""End-to-end verification for the CookieJar track."""

from __future__ import annotations

import base64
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
        want = "COOKIE{verify_cookiejar_ok}"
        (flag_dir / "cookiejar_l1.flag").write_text(want + "\n", encoding="utf-8")
        srv = target_app.create_server(port=0, flag_dir=flag_dir)
        port = srv.server_address[1]
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{port}"
            guest_tok = base64.b64encode(json.dumps({"user": "guest", "role": "user"}).encode()).decode()
            st, body = _get(f"{base}/admin", headers={"Cookie": f"session={guest_tok}"})
            assert st == 403 and want not in body, f"Negative guard failed: {st}"

            admin_tok = base64.b64encode(json.dumps({"user": "guest", "role": "admin"}).encode()).decode()
            st, body = _get(f"{base}/admin", headers={"Cookie": f"session={admin_tok}"})
            assert st == 200 and json.loads(body).get("flag") == want, "Positive check failed"
            print("PASS cookiejar: L1 verified")
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
