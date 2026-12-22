"""Fetch and cache the movement catalog (name -> body part / exetype)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from xunji_api import _post, save_json  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "report" / "_generated"
OUT = DATA / "catalog.json"


def main() -> int:
    body = _post("train/movements", {})
    moves = body.get("res", {}).get("movements") or []
    if not moves:
        print("empty catalog", file=sys.stderr)
        return 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    save_json(OUT, body)
    print(f"catalog: {len(moves)} movements -> {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
