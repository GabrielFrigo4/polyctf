"""E2E verifier for PolyCTF track binexp-matrix."""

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
    url = base_url + path
    try:
        with urllib.request.urlopen(url, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8"))


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="polyctf-verify-binexp-") as tmp:
        flag_dir = Path(tmp) / "flags"
        build_dir = Path(tmp) / "build"
        flag_dir.mkdir(parents=True)
        flags = {
            "b1": f"POLYCTF{{b1-{secrets.token_hex(6)}}}",
            "b2": f"POLYCTF{{b2-{secrets.token_hex(6)}}}",
            "b3": f"POLYCTF{{b3-{secrets.token_hex(6)}}}",
            "b4": f"POLYCTF{{b4-{secrets.token_hex(6)}}}",
        }
        for idx, key in enumerate(("b1", "b2", "b3", "b4"), start=1):
            (flag_dir / f"flag{idx}.txt").write_text(flags[key] + "\n", encoding="utf-8")

        compiled = app.compile_labs(build_dir=build_dir)
        cases = {
            "b1": ("guest", "A" * 33),
            "b2": ("alloc_guest,check", "alloc_guest,free_guest,reuse:ADMIN_ops,check"),
            "b3": ("hello_world", "%3$s"),
            "b4": ("mode=enforce;exec=allow", "mode=enforce;read=flag;net=deny;exec=deny;write=deny"),
        }
        for key, (neg_arg, pos_arg) in cases.items():
            neg = app.run_lab(compiled[key], neg_arg, flag_dir)
            assert neg.returncode != 0, f"{key} negative CLI case unexpectedly succeeded"
            assert flags[key] not in neg.stdout, f"{key} leaked flag on negative CLI input"

            pos = app.run_lab(compiled[key], pos_arg, flag_dir)
            assert pos.returncode == 0, f"{key} positive CLI case failed: {pos.stdout!r}"
            assert flags[key] in pos.stdout, f"{key} missing dynamic flag in CLI output: {pos.stdout!r}"

        srv = app.create_server(port=0, flag_dir=flag_dir)
        port = srv.server_address[1]
        base_url = f"http://127.0.0.1:{port}"
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            code, health = http_get(base_url, "/health")
            assert code == 200 and health.get("track") == "binexp-matrix"

            http_cases = {
                "b1": ("input", "guest", "A" * 33),
                "b2": ("ops", "alloc_guest,free_guest,reuse:nobody,check", "alloc_guest,free_guest,reuse:ADMIN_root,check"),
                "b3": ("fmt", "%1$s", "%3$s"),
                "b4": ("policy", "mode=enforce;net=allow;read=flag", "mode=enforce;read=flag;net=deny;exec=deny;write=deny"),
            }
            for key, (param, neg_val, pos_val) in http_cases.items():
                neg_q = urllib.parse.urlencode({param: neg_val})
                pos_q = urllib.parse.urlencode({param: pos_val})

                ncode, nbody = http_get(base_url, f"/api/{key}?{neg_q}")
                assert ncode == 403, f"{key} negative HTTP status expected 403, got {ncode}"
                assert flags[key] not in json.dumps(nbody), f"{key} leaked flag on negative HTTP request"

                pcode, pbody = http_get(base_url, f"/api/{key}?{pos_q}")
                assert pcode == 200, f"{key} positive HTTP status expected 200, got {pcode}"
                assert flags[key] in str(pbody.get("output", "")), f"{key} missing flag in HTTP response"
        finally:
            srv.shutdown()
            srv.server_close()

    print("PASS binexp-matrix (4/4 C11 + HTTP levels)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
