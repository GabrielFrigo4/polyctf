"""Runnable C11 binary exploitation lab service for PolyCTF track binexp-matrix."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

DEFAULT_PORT = 8401
DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")
TRACK_DIR = Path(__file__).resolve().parent
SRC_DIR = TRACK_DIR / "src"

BINARIES: dict[str, tuple[str, str, str]] = {
    "b1": ("b1_stack.c", "b1_stack", "input"),
    "b2": ("b2_heap.c", "b2_heap", "ops"),
    "b3": ("b3_format.c", "b3_format", "fmt"),
    "b4": ("b4_sandbox.c", "b4_sandbox", "policy"),
}


def compile_labs(build_dir: Path | None = None) -> dict[str, Path]:
    """Compile the four C11 lab binaries into build_dir using the system cc."""
    compiler = shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
    if not compiler:
        raise RuntimeError("No C compiler (cc/clang/gcc) found in PATH")
    target_dir = build_dir or Path(tempfile.mkdtemp(prefix="polyctf-binexp-"))
    target_dir.mkdir(parents=True, exist_ok=True)
    compiled: dict[str, Path] = {}
    for key, (src_name, bin_name, _) in BINARIES.items():
        src_path = SRC_DIR / src_name
        out_path = target_dir / bin_name
        if not out_path.is_file() or out_path.stat().st_mtime < src_path.stat().st_mtime:
            proc = subprocess.run(
                [compiler, "-std=c11", "-O1", "-Wall", "-Wextra", "-o", str(out_path), str(src_path)],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            if proc.returncode != 0:
                raise RuntimeError(f"Failed to compile {src_name}: {proc.stderr.strip()}")
        compiled[key] = out_path
    return compiled


def run_lab(binary: Path, arg: str, flag_dir: Path) -> subprocess.CompletedProcess[str]:
    """Execute a compiled lab binary with an isolated POLYCTF_FLAG_DIR."""
    env = dict(os.environ)
    env["POLYCTF_FLAG_DIR"] = str(flag_dir)
    return subprocess.run(
        [str(binary), arg],
        env=env,
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )


def create_server(port: int = DEFAULT_PORT, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    """Create a loopback-only HTTP runner exposing the compiled C11 labs."""
    resolved_flag_dir = Path(flag_dir) if flag_dir is not None else Path(
        os.environ.get("POLYCTF_FLAG_DIR", str(DEFAULT_FLAG_DIR))
    )
    compiled = compile_labs()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def _send_json(self, status: int, payload: dict[str, object]) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path in ("/", "/health"):
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "track": "binexp-matrix",
                        "codename": "Seven Kernels",
                        "compiled": sorted(compiled.keys()),
                        "endpoints": [f"/api/{k}" for k in sorted(BINARIES.keys())],
                    },
                )
                return

            qs = parse_qs(parsed.query)
            parts = parsed.path.strip("/").split("/")
            if len(parts) == 2 and parts[0] == "api" and parts[1] in BINARIES:
                key = parts[1]
                _, _, param_name = BINARIES[key]
                arg = qs.get(param_name, [""])[0]
                if len(arg) > 512:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "input_too_large"})
                    return
                proc = run_lab(compiled[key], arg, resolved_flag_dir)
                stdout = proc.stdout.strip()
                status = HTTPStatus.OK if proc.returncode == 0 else HTTPStatus.FORBIDDEN
                self._send_json(
                    status,
                    {
                        "ok": proc.returncode == 0,
                        "level": key,
                        "returncode": proc.returncode,
                        "output": stdout,
                    },
                )
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "not_found"})

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


if __name__ == "__main__":
    listen_port = int(os.environ.get("PORT", str(DEFAULT_PORT)))
    srv = create_server(port=listen_port)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
