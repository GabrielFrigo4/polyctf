"""E2E verifier for PolyCTF track blueteam-dfir."""

from __future__ import annotations

import json
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path

TRACK_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TRACK_DIR))

import app as target_app  # noqa: E402


def _req(url: str, payload: dict[str, object] | None = None) -> tuple[int, str]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="replace")


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        flag_dir = Path(tmp)
        expected = {}
        for idx in range(1, 5):
            fname = f"flag{idx}.txt"
            fval = f"POLYCTF{{verify-blueteam-dfir-l{idx}-ok}}"
            (flag_dir / fname).write_text(fval + "\n", encoding="utf-8")
            expected[fname] = fval

        srv = target_app.create_server(port=0, flag_dir=flag_dir)
        port = srv.server_address[1]
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{port}"
            st, body = _req(f"{base}/nonexistent")
            assert st == 404, f"Expected 404, got {st}"
            for fval in expected.values():
                assert fval not in body, "Flag leaked on 404"

            auth_ev = target_app.parse_auth_log()
            unit_ev = target_app.parse_anomalous_unit()
            pf_ev = target_app.parse_pflog_anomaly()
            rule_name = target_app.parse_yara_rule_name()

            checks = [
                ("flag1.txt", "/api/l1/timeline", {"timestamp": "bad", "user": "nobody"}, auth_ev),
                ("flag2.txt", "/api/l2/persistence", {"unit": "sshd.service", "user": "root"}, unit_ev),
                ("flag3.txt", "/api/l3/firewall", {"action": "PASS", "dport": "80"}, pf_ev),
                (
                    "flag4.txt",
                    "/api/l4/report",
                    {"rule": "unknown", "logs_immutable": False},
                    {"rule": rule_name, "logs_immutable": True},
                ),
            ]

            for fname, path, neg_body, pos_body in checks:
                st_neg, body_neg = _req(f"{base}{path}", neg_body)
                assert st_neg in (400, 401, 403), f"Negative guard failed for {fname}: {st_neg}"
                for fval in expected.values():
                    assert fval not in body_neg, f"Flag leaked on negative guard for {fname}"

                st_ok, body_ok = _req(f"{base}{path}", pos_body)
                assert st_ok == 200, f"Positive check failed for {fname}: {st_ok} {body_ok}"
                assert json.loads(body_ok).get("flag") == expected[fname], f"Flag mismatch for {fname}"

            print("PASS blueteam-dfir: all negative guards and positive level checks verified")
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
