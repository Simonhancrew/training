"""Minimal stdlib-only client for the Xunji training-data Open API.

Reads the API key out of docs/xunji-train-skills.md so the
key is never hard-coded here and never printed in full.
"""

from __future__ import annotations

import gzip
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SKILL_MD = ROOT / "docs" / "xunji-train-skills.md"

TRAINS_BASE = "https://trains.xunjiapp.cn"
PLAN_BASE = "https://api.xunjiapp.cn"

_KEY_RE = re.compile(r"xjllm_[0-9a-fA-F]+")
_key_cache: dict[str, str] = {}

UA = "xunji-analytics/0.1 (+python-urllib)"


def _key() -> str:
    if "key" not in _key_cache:
        text = SKILL_MD.read_text(encoding="utf-8")
        m = _KEY_RE.search(text)
        if not m:
            raise RuntimeError("no xjllm_* API key found in docs/xunji-train-skills.md")
        _key_cache["key"] = m.group(0)
    return _key_cache["key"]


def mask(value: str) -> str:
    return value[:8] + "..." + value[-4:] if len(value) > 16 else "***"


def _decode(raw: bytes, encoding: str | None) -> dict:
    if encoding == "gzip" or raw[:2] == b"\x1f\x8b":
        try:
            raw = gzip.decompress(raw)
        except OSError:
            pass
    body = json.loads(raw.decode("utf-8"))
    if not isinstance(body, dict):
        raise RuntimeError(f"unexpected payload type {type(body).__name__}")
    return body


def _post(url: str, payload: dict, *, retries: int = 4, timeout: int = 60) -> dict:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={
            "Authorization": f"Bearer {_key()}",
            "Content-Type": "application/json",
            "Accept-Encoding": "gzip",
            "User-Agent": UA,
        },
    )
    last: Exception | None = None
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
                return _decode(raw, resp.headers.get("Content-Encoding"))
        except urllib.error.HTTPError as exc:
            raw = exc.read()
            if exc.code >= 500 and attempt < retries - 1:
                last = exc
                time.sleep(2 * (attempt + 1))
                continue
            try:
                return _decode(raw, exc.headers.get("Content-Encoding"))
            except Exception:  # noqa: BLE001
                raise RuntimeError(f"HTTP {exc.code}: {raw[:300]!r}") from None
        except Exception as exc:  # noqa: BLE001
            last = exc
            if attempt == retries - 1:
                break
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"request failed: {last}")


def fetch_day(datestr: str, full: bool = True, *, wait_on_rate_limit: bool = True) -> dict:
    """POST /api_trains_for_llm_v2 for one datestr."""
    payload = {
        "schema_version": "train_open_api_v2",
        "datestr": datestr,
        "include_full_data": bool(full),
    }
    url = f"{TRAINS_BASE}/api_trains_for_llm_v2"
    body = _post(url, payload)
    if _is_rate_limited(body) and wait_on_rate_limit:
        time.sleep(_retry_after(body) + 0.5)
        body = _post(url, payload)
    return body


def _is_rate_limited(body: dict) -> bool:
    blob = json.dumps(body, ensure_ascii=False).lower()
    return "too frequent" in blob or "too_frequent" in blob


def _retry_after(body: dict, default: float = 15.0) -> float:
    blob = json.dumps(body, ensure_ascii=False)
    m = re.search(r'"?retry_after_ms"?\s*:\s*(\d+)', blob)
    if m:
        return int(m.group(1)) / 1000.0
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:s|秒)", blob)
    if m:
        return float(m.group(1))
    return default


def plan_list() -> dict:
    return _post(
        f"{PLAN_BASE}/open/plan/query_gzip",
        {"schema_version": "plan_open_api_v1", "action": "list"},
    )


def plan_get(plan_ref: str, start: str, end: str, include_movements: bool = True) -> dict:
    return _post(
        f"{PLAN_BASE}/open/plan/query_gzip",
        {
            "schema_version": "plan_open_api_v1",
            "action": "get",
            "plan_ref": plan_ref,
            "start_date": start,
            "end_date": end,
            "include_movements": include_movements,
        },
    )


if __name__ == "__main__":
    import sys

    day = sys.argv[1] if len(sys.argv) > 1 else time.strftime("%Y-%m-%d")
    print(f"key {mask(_key())}")
    print(json.dumps(fetch_day(day), ensure_ascii=False, indent=2)[:5000])
