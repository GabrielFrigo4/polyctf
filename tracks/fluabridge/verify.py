"""End-to-end verification for the FluaBridge track."""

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
        f1 = "FLUABRIDGE{verify_l1_ok}"
        f2 = "FLUABRIDGE{verify_l2_ok}"
        (flag_dir / "fluabridge_l1.flag").write_text(f1 + "\n", encoding="utf-8")
        (flag_dir / "fluabridge_l2.flag").write_text(f2 + "\n", encoding="utf-8")
        srv = target_app.create_server(port=0, flag_dir=flag_dir)
        port = srv.server_address[1]
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{port}"
            st, body = _get(f"{base}/api/config")
            assert st == 403 and f1 not in body, f"L1 negative guard failed: {st}"
            st, body = _get(f"{base}/api/config", headers={"X-Bridge-Token": "flua-audit-readonly"})
            assert st == 200 and json.loads(body).get("flag") == f1, "L1 positive check failed"

            st, body = _get(f"{base}/api/jail/manifest?jail=other&path=etc/passwd")
            assert st == 400 and f2 not in body, f"L2 negative guard failed: {st}"
            st, body = _get(f"{base}/api/jail/manifest?jail=bridge0&path=etc/bridge/policy.conf")
            assert st == 200 and json.loads(body).get("flag") == f2, "L2 positive check failed"
            print("PASS fluabridge: L1 and L2 verified")
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
