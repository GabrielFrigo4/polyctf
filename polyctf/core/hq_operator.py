"""Optional HQ operator: loopback-only local LLM hints grounded on non-spoiler track material."""

from __future__ import annotations

import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from polyctf.core.security import PolyCTFSecurityError, ensure_loopback_host

DEFAULT_HQ_URL = "http://127.0.0.1:11434"
DEFAULT_HQ_MODEL = "gemma4:e4b"
STATUS_TTL_SECONDS = 30.0
STATUS_TIMEOUT_SECONDS = 1.5
ASK_TIMEOUT_SECONDS = 60.0
MAX_QUESTION_CHARS = 600
MAX_CONTEXT_CHARS = 6000
REDACTED = "[REDACTED]"

_FLAG_RE = re.compile(r"\b(?:POLYCTF|LEDGER)\{[^}\n]*\}")
_CACHE_LOCK = threading.Lock()
_CACHE: dict[str, Any] = {"stamp": None, "value": None}

SYSTEM_PROMPT = (
    "You are the HQ operator of a CTF training range. Give short, in-universe hints "
    "that nudge the player toward the next step. Never reveal flags, full solutions, "
    "exploit commands or writeups. Answer in the language of the question."
)


def hq_url() -> str:
    """Return the validated HQ base URL (loopback host, http scheme only, no trailing slash)."""
    raw = os.environ.get("POLYCTF_HQ_URL", "").strip() or DEFAULT_HQ_URL
    parsed = urllib.parse.urlsplit(raw)
    if parsed.scheme != "http":
        raise PolyCTFSecurityError(f"HQ URL scheme must be http, got {parsed.scheme!r}")
    ensure_loopback_host(parsed.hostname)
    netloc = f"127.0.0.1:{parsed.port}" if parsed.port else "127.0.0.1"
    return f"http://{netloc}"


def hq_model() -> str:
    """Return the configured HQ model name."""
    return os.environ.get("POLYCTF_HQ_MODEL", "").strip() or DEFAULT_HQ_MODEL


def _http_json(method: str, url: str, payload: dict[str, Any] | None, timeout: float) -> dict[str, Any]:
    """Perform a JSON HTTP request and return the decoded object; patchable in tests."""
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
        body = json.loads(response.read().decode("utf-8"))
    if not isinstance(body, dict):
        raise ValueError("HQ endpoint returned a non-object JSON payload")
    return body


def _model_matches(wanted: str, installed: str) -> bool:
    if wanted == installed:
        return True
    return ":" not in wanted and installed.split(":", 1)[0] == wanted


def _probe() -> dict[str, Any]:
    model = hq_model()
    try:
        base = hq_url()
    except PolyCTFSecurityError as exc:
        return {"available": False, "model": model, "reason": f"invalid-url: {exc}", "url": ""}
    try:
        body = _http_json("GET", f"{base}/api/tags", None, STATUS_TIMEOUT_SECONDS)
    except (OSError, ValueError, urllib.error.URLError) as exc:
        return {"available": False, "model": model, "reason": f"offline: {exc}", "url": base}
    names = [
        str(item.get("name", item.get("model", "")))
        for item in body.get("models", [])
        if isinstance(item, dict)
    ]
    if not any(_model_matches(model, name) for name in names):
        return {"available": False, "model": model, "reason": "model-missing", "url": base}
    return {"available": True, "model": model, "reason": "ok", "url": base}


def hq_status(force: bool = False) -> dict[str, Any]:
    """Return HQ availability, cached for 30 seconds; never raises on offline or missing model."""
    now = time.monotonic()
    with _CACHE_LOCK:
        stamp = _CACHE["stamp"]
        if not force and stamp is not None and now - stamp < STATUS_TTL_SECONDS:
            return dict(_CACHE["value"])
    result = _probe()
    with _CACHE_LOCK:
        _CACHE["stamp"] = time.monotonic()
        _CACHE["value"] = result
    return dict(result)


def reset_cache() -> None:
    """Drop the cached HQ status."""
    with _CACHE_LOCK:
        _CACHE["stamp"] = None
        _CACHE["value"] = None


def sanitize_text(text: str, flag_prefix: str | None = None) -> str:
    """Replace any flag-shaped token (POLYCTF, LEDGER or the track prefix) with ``[REDACTED]``."""
    cleaned = _FLAG_RE.sub(REDACTED, str(text))
    prefix = (flag_prefix or "").strip()
    if prefix:
        cleaned = re.sub(rf"\b{re.escape(prefix)}\{{[^}}\n]*\}}", REDACTED, cleaned, flags=re.IGNORECASE)
    return cleaned


def _build_context(engine: Any, track: Any, level: int | None) -> str:
    parts = [f"Track: {track.track_id}", f"Summary: {track.summary}"]
    if level is not None:
        parts.append(f"Level {level} briefing: {track.get_level(level).briefing}")
    dossier = engine.get_dossier(track.track_id)
    if dossier.get("has_dossier"):
        parts.append(f"Dossier:\n{dossier.get('content', '')}")
    almanac = engine.get_almanac(track.track_id)
    if almanac.get("has_almanac"):
        parts.append(f"Almanac:\n{almanac.get('content', '')}")
    joined = "\n\n".join(parts)
    return sanitize_text(joined, track.flag_prefix)[:MAX_CONTEXT_CHARS]


def hq_ask(
    engine: Any,
    track_id: str,
    question: str,
    os_id: str | None = None,
    level: int | None = None,
) -> dict[str, Any]:
    """Ask the HQ operator for a hint; returns ``{"ok", "answer", "model", "reason"}`` and never raises on HQ failure."""
    status = hq_status()
    model = str(status.get("model", hq_model()))
    if not status.get("available"):
        return {"ok": False, "answer": "", "model": model, "reason": str(status.get("reason", "unavailable"))}
    track = engine.get_track(track_id)
    text = str(question).strip()[:MAX_QUESTION_CHARS]
    if not text:
        raise ValueError("Question must not be empty")
    context = _build_context(engine, track, level)
    scope = f"Target OS: {os_id}\n" if os_id else ""
    payload = {
        "model": model,
        "stream": False,
        "think": False,
        "keep_alive": "2m",
        "options": {"num_predict": 256, "temperature": 0.4},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"{scope}{context}\n\nPlayer question: {sanitize_text(text, track.flag_prefix)}"},
        ],
    }
    try:
        body = _http_json("POST", f"{status['url']}/api/chat", payload, ASK_TIMEOUT_SECONDS)
    except (OSError, ValueError, urllib.error.URLError) as exc:
        reset_cache()
        return {"ok": False, "answer": "", "model": model, "reason": f"request-failed: {exc}"}
    message = body.get("message")
    raw = str(message.get("content", "")) if isinstance(message, dict) else ""
    return {
        "ok": bool(raw.strip()),
        "answer": sanitize_text(raw.strip(), track.flag_prefix),
        "model": model,
        "reason": "ok" if raw.strip() else "empty-response",
    }
