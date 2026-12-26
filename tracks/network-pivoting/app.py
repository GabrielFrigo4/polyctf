"""Python supervisor wrapping the Node.js multi-port loopback relay for track network-pivoting."""

from __future__ import annotations

import os
import subprocess
import threading
import time
from pathlib import Path

DEFAULT_PORT = 8301
DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")
TRACK_DIR = Path(__file__).resolve().parent
RELAY_SCRIPT = TRACK_DIR / "relay.mjs"


class NodeRelayServer:
    """Thin server facade compatible with ThreadingHTTPServer lifecycle used by verify.py."""

    def __init__(self, port: int = DEFAULT_PORT, flag_dir: Path | None = None) -> None:
        env = os.environ.copy()
        env["PORT"] = str(port)
        if flag_dir is not None:
            env["POLYCTF_FLAG_DIR"] = str(flag_dir)
        elif "POLYCTF_FLAG_DIR" not in env:
            env["POLYCTF_FLAG_DIR"] = str(DEFAULT_FLAG_DIR)

        self._proc = subprocess.Popen(
            ["node", str(RELAY_SCRIPT)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
        )
        assert self._proc.stdout is not None
        ready_line = self._proc.stdout.readline().strip()
        if not ready_line.startswith("READY "):
            stderr_out = self._proc.stderr.read() if self._proc.stderr else ""
            self.server_close()
            raise RuntimeError(f"Failed to start node relay: {ready_line!r} {stderr_out}")
        bound_port = int(ready_line.split()[1])
        self.server_address = ("127.0.0.1", bound_port)
        self._stop = threading.Event()

    def serve_forever(self) -> None:
        while not self._stop.is_set() and self._proc.poll() is None:
            time.sleep(0.05)

    def shutdown(self) -> None:
        self._stop.set()

    def server_close(self) -> None:
        self._stop.set()
        if self._proc.poll() is None:
            self._proc.terminate()
            try:
                self._proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self._proc.kill()
                self._proc.wait(timeout=3)


def create_server(port: int = DEFAULT_PORT, flag_dir: Path | None = None) -> NodeRelayServer:
    """Create and start the loopback-only Node.js relay server for track network-pivoting."""
    return NodeRelayServer(port=port, flag_dir=flag_dir)


if __name__ == "__main__":
    listen_port = int(os.environ.get("PORT", str(DEFAULT_PORT)))
    srv = create_server(port=listen_port)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
