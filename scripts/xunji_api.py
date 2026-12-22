"""Xunji Open API v3. Standard library only. No automatic write retries."""
from __future__ import annotations

import datetime as dt
import gzip
import json
import os
import re
import time
import urllib.error
import urllib.request
from collections import deque
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT / ".env.xunji-v3"
HOSTS = {"train": "trains", "templates": "trains", "plan": "api",
         "food": "eatings", "body": "api"}
READS = {"train/query", "train/movements", "templates/sync", "plan/query",
         "food/query", "food/search", "food/templates/list", "body/query"}
_calls = deque()
_last = {}


def _key() -> str:
    name = "XUNJI_V3_API_KEY"
    key = os.environ.get(name, "").strip()
    if not key and ENV_FILE.is_file():
        for line in ENV_FILE.read_text(encoding="utf-8-sig").splitlines():
            field, sep, value = line.partition("=")
            if sep and field.strip() == name:
                key = value.strip().strip("\"'")
                break
    if not key or not key.isascii() or not key.isprintable() or " " in key:
        raise RuntimeError("Set XUNJI_V3_API_KEY in the environment or .env.xunji-v3")
    return key


def save_json(path: Path, body: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Serialize before touching the existing cache.
    text = json.dumps(body, ensure_ascii=False, indent=2)
    tmp = NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf-8")
    try:
        with tmp:
            tmp.write(text)
        Path(tmp.name).replace(path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def _throttle(endpoint, payload):
    now = time.monotonic()
    while _calls and now - _calls[0] >= 60:
        _calls.popleft()
    bucket = (endpoint, payload.get("datestr") if endpoint == "train/query" else None)
    gap = 30 if endpoint == "train/query" and payload.get("include_full_data") else 15
    wait = max(_last.get(bucket, -60) + gap, _calls[0] + 60 if len(_calls) >= 60 else 0) - now
    if wait > 0:
        time.sleep(wait + .1)
    _last[bucket] = time.monotonic()
    _calls.append(_last[bucket])


def _decode(raw: bytes, encoding: str | None) -> dict:
    if raw.startswith(b"\x1f\x8b"):
        raw = gzip.decompress(raw)
    body = json.loads(raw)
    if not isinstance(body, dict):
        raise RuntimeError("Unexpected Xunji response")
    return body


def _post(endpoint: str, payload: dict, *, wait_on_rate_limit=True) -> dict:
    write = endpoint == "templates/mutate"
    if endpoint not in READS and not write:
        raise ValueError("Unsupported endpoint")
    if write and payload.get("confirmed") is not True:
        raise ValueError("Template changes require confirmation")
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
    if len(data) > 256 * 1024:
        raise ValueError("Request exceeds 256 KiB")
    host = HOSTS[endpoint.split("/")[0]]
    headers = {"Authorization": "Bearer " + _key(), "Content-Type": "application/json",
               "Accept-Encoding": "gzip", "User-Agent": "training/3"}
    req = urllib.request.Request(f"https://{host}.xunjiapp.cn/open/v3/{endpoint}",
                                 data=data, headers=headers)
    for attempt in range(3):
        _throttle(endpoint, payload)
        status = 200
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                body = _decode(resp.read(), resp.headers.get("Content-Encoding"))
        except urllib.error.HTTPError as exc:
            status = exc.code
            try:
                body = _decode(exc.read(), exc.headers.get("Content-Encoding"))
            except (ValueError, OSError, RuntimeError, EOFError):
                body = {}
        except (OSError, ValueError, EOFError):
            status, body = 503, {}
        error = str(body.get("error") or body.get("message") or "").lower().replace("_", " ")
        limited = status == 429 or "too frequent" in error or "retry_after_ms" in body
        if status == 200 and not limited and body.get("success") is not False and not body.get("error") and "res" in body:
            return body
        match = re.search(r'"retry_after_ms"\s*:\s*"?(\d+)', json.dumps(body))
        delay = int(match[1]) / 1000 if match else 15
        if not write and attempt < 2 and ((limited and wait_on_rate_limit) or status >= 500):
            time.sleep(delay + .5 if limited else 2 ** attempt)
            continue
        reason = f"rate limited, wait {delay:g}s" if limited else f"HTTP {status} or invalid response"
        if write:
            reason += ". Verify server state before any further write"
        raise RuntimeError(f"Xunji {endpoint}: {reason}") from None


def fetch_day(datestr: str, full: bool = True, *, wait_on_rate_limit=True) -> dict:
    return _post("train/query", {"datestr": datestr, "include_full_data": full},
                 wait_on_rate_limit=wait_on_rate_limit)


def plan_list() -> dict:
    return _post("plan/query", {"action": "list"})


def plan_get(plan_ref: str, start: str, end: str, include_movements: bool = True) -> dict:
    if not 0 <= (dt.date.fromisoformat(end) - dt.date.fromisoformat(start)).days < 92:
        raise ValueError("Use a range of 1–92 days")
    return _post("plan/query", {"action": "get", "plan_ref": plan_ref,
                 "start_date": start, "end_date": end, "include_movements": include_movements})


if __name__ == "__main__":
    import sys
    day = sys.argv[1] if len(sys.argv) > 1 else dt.date.today().isoformat()
    print(day, len(fetch_day(day)["res"]["trains"]), "sessions")
