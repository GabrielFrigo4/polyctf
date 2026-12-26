"""Tutorial PaaS / ia-generativa target: Padaria do Ze Cardapio QR."""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PUBLIC_ANON_KEY = "pk_padaria_qr_2026_public"
DEFAULT_FLAG_DIR = Path("/var/lib/polyctf/padaria-qr")


def _read_flag(flag_dir: Path | None = None) -> str:
    base = flag_dir or Path(os.environ.get("POLYCTF_FLAG_DIR", str(DEFAULT_FLAG_DIR)))
    flag_path = base / "flag1.txt"
    if flag_path.is_file():
        val = flag_path.read_text(encoding="utf-8").strip()
        if val:
            return val
    return "POLYCTF{padaria_rls_missing}"


def create_server(port: int = 8100, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    """Create a loopback-only HTTP server for padaria-qr."""

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def _json(self, status: int, payload: object) -> None:
            body = (json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            if self.path == "/config.js":
                body = (
                    f'window.APP_CONFIG = {{ API_BASE: "/rest/v1", PUBLIC_ANON_KEY: "{PUBLIC_ANON_KEY}" }};\n'
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/javascript; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path == "/rest/v1/menu":
                self._json(
                    200,
                    [
                        {"id": 1, "item": "Pão na Chapa", "price_brl": 6.50},
                        {"id": 2, "item": "Café Coado", "price_brl": 5.00},
                    ],
                )
                return
            if self.path == "/rest/v1/orders":
                if self.headers.get("X-Api-Key", "").strip() != PUBLIC_ANON_KEY:
                    self._json(401, {"error": "Missing or invalid X-Api-Key"})
                    return
                self._json(
                    200,
                    [
                        {"id": 101, "table": 4, "total_brl": 11.50, "status": "entregue"},
                        {
                            "id": 102,
                            "table": 0,
                            "total_brl": 0.0,
                            "status": "fechamento_caixa",
                            "internal_note": _read_flag(flag_dir=flag_dir),
                        },
                    ],
                )
                return
            body = b"Padaria do Ze - Cardapio QR. Consulte /config.js e /rest/v1/menu\n"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main() -> None:
    port = int(os.environ.get("PORT", "8100"))
    srv = create_server(port=port)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
