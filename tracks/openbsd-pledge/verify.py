"""E2E verifier for PolyCTF track openbsd-pledge."""

from __future__ import annotations

import json
import secrets
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path

TRACK_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TRACK_DIR))

import app  # noqa: E402


def http_get(base_url: str, path: str, headers: dict[str, str] | None = None) -> tuple[int, dict[str, object]]:
    req = urllib.request.Request(base_url + path, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8"))


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="polyctf-verify-openbsd-") as tmp:
        flag_dir = Path(tmp)
        flags = [f"POLYCTF{{obsd{i}-{secrets.token_hex(6)}}}" for i in range(1, 5)]
        for i, val in enumerate(flags, start=1):
            (flag_dir / f"flag{i}.txt").write_text(val + "\n", encoding="utf-8")

        srv = app.create_server(port=0, flag_dir=flag_dir)
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            code, health = http_get(base, "/health")
            assert code == 200 and health.get("track") == "openbsd-pledge"

            c, b = http_get(base, "/api/httpd/fetch?path=/internal/relay-status")
            assert c == 403 and flags[0] not in json.dumps(b)
            c, b = http_get(base, "/api/httpd/fetch?path=/internal/relay-status", {"X-Relay-Profile": "trusted-relay"})
            assert c == 200 and b.get("flag") == flags[0]

            c, b = http_get(base, "/api/pledge/eval?promises=stdio,rpath,exec&unveil=/var/lib/polyctf:r&syscall=open&path=/var/lib/polyctf/flag2.txt")
            assert c == 403 and flags[1] not in json.dumps(b)
            c, b = http_get(base, "/api/pledge/eval?promises=stdio,rpath&unveil=/var/lib/polyctf:r&syscall=open&path=/var/lib/polyctf/flag2.txt")
            assert c == 200 and b.get("flag") == flags[1]

            c, b = http_get(base, "/api/doas/check?user=ops&mode=0600")
            assert c == 403 and flags[2] not in json.dumps(b)
            c, b = http_get(base, "/api/doas/check?user=auditor&mode=0600")
            assert c == 200 and b.get("flag") == flags[2]

            c, b = http_get(base, "/api/hardcore/verify?chroot=/var/www&pledge=stdio,rpath&doas_mode=0644&pf_default=block")
            assert c == 403 and flags[3] not in json.dumps(b)
            c, b = http_get(base, "/api/hardcore/verify?chroot=/var/www&pledge=stdio,rpath&doas_mode=0600&pf_default=block")
            assert c == 200 and b.get("flag") == flags[3]
        finally:
            srv.shutdown()
            srv.server_close()

    print("PASS openbsd-pledge (4/4 levels)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
