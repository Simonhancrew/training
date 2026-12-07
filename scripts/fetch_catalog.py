"""Fetch and cache the movement catalog (name -> body part / exetype)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from xunji_api import TRAINS_BASE, _post  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "report" / "_generated"
OUT = DATA / "catalog.json"


def main() -> int:
    body = _post(f"{TRAINS_BASE}/api_movement_catalog_for_llm_v2", {"schema_version": "train_open_api_v2"})
    moves = body.get("res", {}).get("movements") or []
    if not moves:
        print("empty catalog", file=sys.stderr)
        return 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(body, ensure_ascii=False), encoding="utf-8")
    print(f"catalog: {len(moves)} movements -> {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
