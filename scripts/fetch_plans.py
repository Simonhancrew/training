"""Read Xunji training plans (read-only).

Usage:
    python scripts/fetch_plans.py list
    python scripts/fetch_plans.py get <plan_ref> 2026-12-14 2027-07-25

The plan API is read-only. This script never imports, creates or edits a
Xunji plan; exercises are entered manually in the app.

Output:
    report/_generated/plans_list.json
    report/_generated/plan_<ref>.json
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

from xunji_api import ROOT, mask, plan_get, plan_list, _key

OUT = ROOT / "report" / "_generated"


def _safe(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_")
    return cleaned or "plan"


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="list plans")

    get = sub.add_parser("get", help="read one plan for a date range")
    get.add_argument("plan_ref")
    get.add_argument("start", nargs="?", default=dt.date.today().isoformat())
    get.add_argument("end", nargs="?", default=dt.date.today().isoformat())
    get.add_argument("--no-movements", action="store_true", help="omit movement details")

    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"key {mask(_key())}")

    if args.cmd == "list":
        body = plan_list()
        (OUT / "plans_list.json").write_text(
            json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        plans = body.get("res", {}).get("plans") or body.get("res") or []
        if isinstance(plans, list):
            if not plans:
                print("0 plans")
            for p in plans:
                if isinstance(p, dict):
                    print(
                        f"{p.get('plan_ref') or p.get('id') or '?':<24} "
                        f"{p.get('name') or p.get('title') or '?'}"
                    )
        print(f"-> {OUT / 'plans_list.json'}")
        return 0

    start = dt.date.fromisoformat(args.start)
    end = dt.date.fromisoformat(args.end)
    if end < start:
        ap.error("end before start")
    body = plan_get(args.plan_ref, start.isoformat(), end.isoformat(), not args.no_movements)
    path = OUT / f"plan_{_safe(args.plan_ref)}.json"
    path.write_text(json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"-> {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
