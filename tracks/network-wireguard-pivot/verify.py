"""End-to-end verification for the WireGuard Pivot track."""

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
            "wg_pivot_l1.flag": "WGPIVOT{verify_l1_ok}",
            "wg_pivot_l2.flag": "WGPIVOT{verify_l2_ok}",
            "wg_pivot_l3.flag": "WGPIVOT{verify_l3_ok}",
        }
        for name, val in flags.items():
            (flag_dir / name).write_text(val + "\n", encoding="utf-8")
        srv = target_app.create_server(port=0, flag_dir=flag_dir)
        port = srv.server_address[1]
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{port}"
            st, body = _get(f"{base}/api/tunnel/status?peer=unknown")
            assert st == 403 and flags["wg_pivot_l1.flag"] not in body
            st, body = _get(f"{base}/api/tunnel/status?peer=peer-audit-netbsd-01")
            assert st == 200 and json.loads(body).get("flag") == flags["wg_pivot_l1.flag"]

            st, body = _get(f"{base}/api/firewall/check")
            assert st == 403 and flags["wg_pivot_l2.flag"] not in body
            st, body = _get(f"{base}/api/firewall/check", headers={"X-Transit-Iface": "wg0"})
            assert st == 200 and json.loads(body).get("flag") == flags["wg_pivot_l2.flag"]

            st, body = _get(f"{base}/api/route/inspect?subnet=0.0.0.0/0")
            assert st == 400 and flags["wg_pivot_l3.flag"] not in body
            st, body = _get(f"{base}/api/route/inspect?subnet=10.42.0.0/24")
            assert st == 200 and json.loads(body).get("flag") == flags["wg_pivot_l3.flag"]
            print("PASS network-wireguard-pivot: L1-L3 verified")
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
