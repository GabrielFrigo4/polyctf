from __future__ import annotations

import importlib.util
import json
import threading
import urllib.request
from pathlib import Path


def _load_app():
    app_path = Path(__file__).resolve().parent / "app.py"
    spec = importlib.util.spec_from_file_location("elfaudit_app", app_path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    app = _load_app()
    srv = app.create_server(port=0)
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        payload = json.dumps({
            "pie": True,
            "nx": True,
            "canary": True,
            "relro": "full",
            "syscall_sandbox": "seccomp",
        }).encode("utf-8")
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/audit",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        assert resp.status == 200
        assert data.get("receipt") == app.DEFAULT_RECEIPT
        print(data["receipt"])
        return 0
    finally:
        srv.shutdown()
        srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
