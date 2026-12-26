"""E2E verifier for PolyCTF track freebsd-jailhouse."""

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
    with tempfile.TemporaryDirectory(prefix="polyctf-verify-freebsd-") as tmp:
        flag_dir = Path(tmp)
        flags = [f"POLYCTF{{fbsd{i}-{secrets.token_hex(6)}}}" for i in range(1, 5)]
        for i, val in enumerate(flags, start=1):
            (flag_dir / f"flag{i}.txt").write_text(val + "\n", encoding="utf-8")

        srv = app.create_server(port=0, flag_dir=flag_dir)
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            code, health = http_get(base, "/health")
            assert code == 200 and health.get("track") == "freebsd-jailhouse"

            c, b = http_get(base, "/api/jail/inspect?jail=strictweb&param=allow.mount.devfs")
            assert c == 403 and flags[0] not in json.dumps(b)
            c, b = http_get(base, "/api/jail/inspect?jail=edgeweb&param=allow.mount.devfs")
            assert c == 200 and b.get("flag") == flags[0]

            c, b = http_get(base, "/api/zfs/read?dataset=zroot/jails/edgeweb&snap=head")
            assert c == 200 and flags[1] not in json.dumps(b)
            c, b = http_get(base, "/api/zfs/read?dataset=zroot/jails/edgeweb&snap=pre-rotate")
            assert c == 200 and flags[1] in json.dumps(b)

            c, b = http_get(base, "/api/capsicum/open?mode=open&rights=CAP_READ,CAP_LOOKUP&target=flag3.txt")
            assert c == 403 and flags[2] not in json.dumps(b)
            c, b = http_get(base, "/api/capsicum/open?mode=openat&rights=CAP_READ,CAP_WRITE&target=flag3.txt")
            assert c == 403 and flags[2] not in json.dumps(b)
            c, b = http_get(base, "/api/capsicum/open?mode=openat&rights=CAP_READ,CAP_LOOKUP&target=flag3.txt")
            assert c == 200 and b.get("flag") == flags[2]

            c, b = http_get(base, "/api/pf/audit?proto=tcp&port=22&policy=default-deny")
            assert c == 403 and flags[3] not in json.dumps(b)
            c, b = http_get(base, "/api/pf/audit?proto=tcp&port=443&policy=default-deny")
            assert c == 200 and b.get("flag") == flags[3]
        finally:
            srv.shutdown()
            srv.server_close()

    print("PASS freebsd-jailhouse (4/4 levels)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
