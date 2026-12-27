"""Cross-platform background daemon launcher and lifecycle control for PolyCTF Web UI."""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import webbrowser
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from polyctf import __version__
from polyctf.core.state import get_data_dir


def get_runtime_dir() -> Path:
    """Return a private runtime directory for web.json and web.log."""
    if os.environ.get("POLYCTF_STATE_DIR") or os.environ.get("POLYCTF_HOME"):
        base = get_data_dir() / "run"
    elif sys.platform != "win32" and os.environ.get("XDG_RUNTIME_DIR"):
        base = Path(os.environ["XDG_RUNTIME_DIR"]) / "polyctf"
    else:
        base = get_data_dir() / "run"
    base.mkdir(parents=True, exist_ok=True)
    if sys.platform != "win32":
        try:
            os.chmod(base, 0o700)
        except OSError:
            pass
    return base


def state_file_path() -> Path:
    """Return the path to the active background server state file."""
    return get_runtime_dir() / "web.json"


def log_file_path() -> Path:
    """Return the path to the background server log file."""
    return get_runtime_dir() / "web.log"


def write_web_state(port: int, shutdown_token: str) -> Path:
    """Atomically write the active server metadata with 0600 permissions."""
    target = state_file_path()
    payload = {
        "pid": os.getpid(),
        "host": "127.0.0.1",
        "port": int(port),
        "url": f"http://127.0.0.1:{int(port)}",
        "started_at": datetime.now(timezone.utc).isoformat(),
        "version": __version__,
        "shutdown_token": shutdown_token,
    }
    raw = json.dumps(payload, indent=2).encode("utf-8")
    fd, tmp_name = tempfile.mkstemp(dir=target.parent, prefix=".web-state-")
    try:
        if sys.platform != "win32":
            try:
                os.fchmod(fd, 0o600)
            except OSError:
                pass
        with os.fdopen(fd, "wb") as fp:
            fp.write(raw)
        os.replace(tmp_name, target)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
    return target


def read_web_state() -> dict[str, Any] | None:
    """Read web.json if present and valid."""
    target = state_file_path()
    if not target.is_file():
        return None
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, json.JSONDecodeError):
        return None


def clear_web_state(expected_pid: int | None = None) -> None:
    """Remove web.json if it belongs to expected_pid (or unconditionally if None)."""
    target = state_file_path()
    if not target.is_file():
        return
    if expected_pid is not None:
        current = read_web_state()
        if current and current.get("pid") != expected_pid:
            return
    try:
        target.unlink()
    except OSError:
        pass


def probe_health(port: int, timeout: float = 0.6) -> dict[str, Any] | None:
    """Check GET /api/health on 127.0.0.1:<port> and confirm app identity."""
    url = f"http://127.0.0.1:{int(port)}/api/health"
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                return None
            data = json.loads(resp.read().decode("utf-8"))
            if isinstance(data, dict) and data.get("app") == "polyctf":
                return data
    except (OSError, urllib.error.URLError, json.JSONDecodeError, ValueError):
        return None
    return None


def web_status() -> dict[str, Any]:
    """Return running/stopped/stale status of the background web server."""
    state = read_web_state()
    if not state:
        return {"status": "stopped", "running": False}
    port = int(state.get("port") or 0)
    health = probe_health(port) if port else None
    if health:
        return {
            "status": "running",
            "running": True,
            "pid": state.get("pid"),
            "port": port,
            "url": state.get("url") or f"http://127.0.0.1:{port}",
            "version": health.get("version", state.get("version", __version__)),
            "started_at": state.get("started_at"),
            "log": str(log_file_path()),
        }
    return {"status": "stale", "running": False, "pid": state.get("pid"), "port": port}


def stop_web_daemon() -> dict[str, Any]:
    """Stop the running background web server cleanly via /api/shutdown or signal fallback."""
    state = read_web_state()
    if not state:
        return {"stopped": True, "already_stopped": True}
    port = int(state.get("port") or 0)
    token = str(state.get("shutdown_token") or "")
    pid = int(state.get("pid") or 0)

    http_stopped = False
    if port and token:
        url = f"http://127.0.0.1:{port}/api/shutdown"
        req = urllib.request.Request(
            url,
            data=b"{}",
            method="POST",
            headers={
                "Content-Type": "application/json",
                "X-PolyCTF-Request": "1",
                "X-PolyCTF-Shutdown-Token": token,
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=2.0) as resp:
                http_stopped = resp.status == 200
        except (OSError, urllib.error.URLError):
            http_stopped = False

    if http_stopped:
        for _ in range(30):
            if probe_health(port, timeout=0.2) is None:
                break
            time.sleep(0.05)
    elif pid > 0:
        try:
            if sys.platform == "win32":
                subprocess.run(
                    ["taskkill", "/PID", str(pid), "/T", "/F"],
                    check=False,
                    capture_output=True,
                    timeout=5,
                )
            else:
                os.kill(pid, signal.SIGTERM)
        except (OSError, subprocess.TimeoutExpired):
            pass

    clear_web_state()
    return {"stopped": True, "pid": pid, "port": port, "method": "http" if http_stopped else "signal"}


def start_web_daemon(port: int, open_browser: bool = True) -> dict[str, Any]:
    """Start the Web UI in a detached background process or reuse an active instance."""
    current = web_status()
    if current.get("running"):
        if open_browser:
            webbrowser.open(str(current["url"]))
        return {**current, "reused": True}
    if current.get("status") == "stale":
        clear_web_state()

    log_path = log_file_path()
    cmd = [sys.executable, "-B", "-m", "polyctf", "web", "--_serve-bg", "--port", str(int(port))]
    kwargs: dict[str, Any] = {"stdin": subprocess.DEVNULL, "close_fds": True}
    if sys.platform == "win32":
        flags = (
            getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
            | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
            | getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        )
        kwargs["creationflags"] = flags
    else:
        kwargs["start_new_session"] = True

    with log_path.open("ab") as log_fp:
        kwargs["stdout"] = log_fp
        kwargs["stderr"] = log_fp
        subprocess.Popen(cmd, **kwargs)

    deadline = time.monotonic() + 6.0
    while time.monotonic() < deadline:
        st = web_status()
        if st.get("running"):
            if open_browser:
                webbrowser.open(str(st["url"]))
            return {**st, "reused": False}
        time.sleep(0.08)

    raise RuntimeError(f"Servidor local não respondeu em 6s. Verifique os logs em {log_path}")
