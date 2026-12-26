"""End-to-end verification for kernellock."""

from __future__ import annotations

import json
import sys
import tempfile
import threading
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import app as target_app  # noqa: E402


def _post(url: str, payload: dict[str, object]) -> dict[str, object]:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=5) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        flag_dir = Path(tmp)
        expected = "KLOCK{verify_kernellock_dynamic}"
        (flag_dir / "audit_receipt.txt").write_text(expected + "\n", encoding="utf-8")

        srv = target_app.create_server(port=0, flag_dir=flag_dir)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            url = f"http://127.0.0.1:{port}/api/compliance"
            weak = _post(url, {"relro": "partial", "wx": True, "sandbox": "disabled"})
            assert weak.get("compliant") is False
            assert "receipt" not in weak
            assert expected not in json.dumps(weak)

            good = _post(url, {"relro": "full", "wx": True, "sandbox": "enabled"})
            assert good.get("compliant") is True
            assert good.get("receipt") == expected
            print("PASS kernellock: negative guard and dynamic receipt verified")
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
