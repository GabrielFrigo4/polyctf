"""E2E verifier for PolyCTF track omnios-zones."""

from __future__ import annotations

import json
import secrets
import sys
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

TRACK_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TRACK_DIR))

import app  # noqa: E402


def http_get(base_url: str, path: str) -> tuple[int, dict[str, object]]:
    try:
        with urllib.request.urlopen(base_url + path, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8"))


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="polyctf-verify-omnios-") as tmp:
        flag_dir = Path(tmp)
        f1 = f"POLYCTF{{omni1-{secrets.token_hex(6)}}}"
        f2 = f"POLYCTF{{omni2-{secrets.token_hex(6)}}}"
        f3 = f"POLYCTF{{omni3-{secrets.token_hex(6)}}}"
        (flag_dir / "flag1.txt").write_text(f1 + "\n", encoding="utf-8")
        (flag_dir / "flag2.txt").write_text(f2 + "\n", encoding="utf-8")
        (flag_dir / "flag3.txt").write_text(f3 + "\n", encoding="utf-8")

        srv = app.create_server(port=0, flag_dir=flag_dir)
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            code, health = http_get(base, "/health")
            assert code == 200 and health.get("track") == "omnios-zones"

            q1_neg = urllib.parse.urlencode({"fmri": "svc:/site/sunlit:default", "prop": "config/bind_addr"})
            c, b = http_get(base, f"/api/smf/manifest?{q1_neg}")
            assert c == 200 and f1 not in json.dumps(b)
            q1_pos = urllib.parse.urlencode({"fmri": "svc:/site/sunlit:default", "prop": "config/secret_token"})
            c, b = http_get(base, f"/api/smf/manifest?{q1_pos}")
            assert c == 200 and b.get("value") == f1

            c, b = http_get(base, "/api/rbac/check?user=viewer&action=audit-excess")
            assert c == 403 and f2 not in json.dumps(b)
            c, b = http_get(base, "/api/rbac/check?user=analyst&action=audit-excess")
            assert c == 200 and b.get("flag") == f2

            c, b = http_get(base, "/api/zone/config?zone=sunlit-strict&check=lofs")
            assert c == 403 and f3 not in json.dumps(b)
            c, b = http_get(base, "/api/zone/config?zone=sunlit-app&check=lofs")
            assert c == 200 and b.get("flag") == f3
        finally:
            srv.shutdown()
            srv.server_close()

    print("PASS omnios-zones (3/3 levels)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
