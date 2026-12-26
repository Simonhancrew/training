"""Fetch Xunji training data day by day with an on-disk per-datestr cache.

Usage:
    python scripts/fetch_trains.py 2026-08-01 2026-10-28
    python scripts/fetch_trains.py --days 90

Saved layout:
    data/YYYY/MM/DD.json       one file per day, all sessions in res.trains
    report/_generated/trains.jsonl          one line per training session (flattened)
    report/_generated/movements.csv         one line per performed set (flattened)
    report/_generated/summary.json          coverage / counts
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import sys
import time
from pathlib import Path

from xunji_api import ROOT, fetch_day, save_json

RAW_DIR = ROOT / "data"
DATA_DIR = ROOT / "report" / "_generated"

# Skill: default read is 15s per user per training day; full data 30s.
FULL = True
DELAY = 1.0


def daterange(start: dt.date, end: dt.date):
    d = start
    while d <= end:
        yield d
        d += dt.timedelta(days=1)


def cache_path(day: str) -> Path:
    date = dt.date.fromisoformat(day)
    return RAW_DIR / f"{date:%Y}" / f"{date:%m}" / f"{date:%d}.json"


def use_cache(path: Path, day: dt.date, *, force: bool, offline: bool, today: dt.date) -> bool:
    """Today is always re-fetched: cache written earlier in the day may miss a later session."""
    return path.exists() and (offline or (not force and day != today))


def load_or_fetch(day: str, force: bool = False) -> dict:
    p = cache_path(day)
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists() and not force:
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    body = fetch_day(day, full=FULL)
    res = body.get("res")
    if not isinstance(res, dict) or not isinstance(res.get("trains"), list):
        raise RuntimeError("Missing training list")
    if res.get("datestr", day) != day or res.get("include_full_data") is False:
        raise RuntimeError("Unexpected date or incomplete mode")
    trains = res["trains"]
    if res.get("truncated") or any(t.get("truncated") or t.get("datestr") != day or
            any(m.get("truncated") for m in t["movements"]) for t in trains):
        raise RuntimeError("Unexpected date or truncated records, cache preserved")
    if p.exists():
        previous = trains_of(json.loads(p.read_text(encoding="utf-8")))
        if {str(t["localid"]) for t in previous} - {str(t["localid"]) for t in trains}:
            raise RuntimeError("Remote session missing, review before replacing local history")
    save_json(p, body)
    return body


def trains_of(body: dict) -> list[dict]:
    res = body.get("res")
    if isinstance(res, list):
        return res
    if isinstance(res, dict):
        trains = res.get("trains") or []
        return trains if isinstance(trains, list) else []
    return []


def load_catalog_types() -> dict[str, str]:
    """name -> body part, from report/_generated/catalog.json when available."""
    p = DATA_DIR / "catalog.json"
    if not p.exists():
        return {}
    try:
        body = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    out: dict[str, str] = {}
    catalog = body.get("res", {})
    for m in (catalog.get("movements") or []) + (catalog.get("custom_movements") or []):
        name = (m.get("name") or "").strip()
        typ = (m.get("type") or "").strip()
        if name and typ and name not in out:
            out[name] = typ
        for alias in m.get("aliases") or []:
            a = (alias or "").strip()
            if a and typ and a not in out:
                out[a] = typ
    return out


CATALOG_TYPES: dict[str, str] = {}
CATALOG_NAMES: list[tuple[str, str]] = []

# Apple Health / export artifacts and cardio names that are not in the catalog.
SPECIAL_TYPES = {
    "TraditionalStrengthTraining": "力量(健康导入)",
    "FunctionalStrengthTraining": "力量(健康导入)",
    "AppleHealthWorkout": "健康导入",
    "Walking": "有氧",
    "Running": "有氧",
    "Cycling": "有氧",
    "Swimming": "有氧",
    "有氧训练": "有氧",
    "拉伸": "拉伸",
    "未知动作": "未知",
}


def _resolve(name: str) -> str:
    if name in CATALOG_TYPES:
        return CATALOG_TYPES[name]
    if name in SPECIAL_TYPES:
        return SPECIAL_TYPES[name]
    # containment: prefer the shortest catalog name that contains the query
    cands = [n for n, _ in CATALOG_NAMES if name and (name in n or n in name)]
    if cands:
        best = min(cands, key=len)
        return CATALOG_TYPES[best]
    import difflib

    match = difflib.get_close_matches(name, [n for n, _ in CATALOG_NAMES], n=1, cutoff=0.8)
    if match:
        return CATALOG_TYPES[match[0]]
    return "未知"


def body_part(name: str | None, inline_type: str | None) -> str:
    if inline_type:
        return inline_type
    if not name:
        return "未知"
    if not CATALOG_TYPES:
        CATALOG_TYPES.update(load_catalog_types())
        if not CATALOG_NAMES:
            p = DATA_DIR / "catalog.json"
            if p.exists():
                body = json.loads(p.read_text(encoding="utf-8"))
                catalog = body.get("res", {})
                for m in (catalog.get("movements") or []) + (catalog.get("custom_movements") or []):
                    n, typ = (m.get("name") or "").strip(), (m.get("type") or "").strip()
                    if n and typ:
                        CATALOG_NAMES.append((n, typ))
    return _resolve(name.strip())


def weight_in_kg(weight, unit) -> float | None:
    try:
        value = float(weight)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(value):
        return None
    unit = (unit or "").strip().lower()
    if unit == "kg":
        return value
    if unit in {"lb", "lbs"}:
        return value * 0.45359237
    return None


def flatten_set(trains: list[dict]) -> tuple[list[dict], list[dict]]:
    sessions: list[dict] = []
    rows: list[dict] = []
    for t in trains:
        day = t.get("datestr") or t.get("date")
        note = t.get("note")
        note_obj: dict = {}
        if isinstance(note, str):
            try:
                note_obj = json.loads(note) if note.strip().startswith("{") else {"text": note}
            except json.JSONDecodeError:
                note_obj = {"text": note}
        elif isinstance(note, dict):
            note_obj = note

        hr = t.get("heartRate") or {}
        if isinstance(hr, (int, float)):
            hr = {"avg": hr}
        mv_names = [m.get("name") for m in (t.get("movements") or []) if m.get("name")]
        total_sets = 0
        for m in t.get("movements") or []:
            total_sets += len(m.get("sets") or [])

        sessions.append(
            {
                "datestr": day,
                "localid": t.get("localid"),
                "title": t.get("title") or note_obj.get("customTitle"),
                "start": t.get("start"),
                "end": t.get("end"),
                "duration_min": round((t.get("end", 0) - t.get("start", 0)) / 60000, 1)
                if t.get("start") and t.get("end")
                else None,
                "movement_count": len(mv_names),
                "movements": " / ".join(mv_names),
                "set_count": total_sets,
                "note_text": note_obj.get("text") or "",
                "trainColor": note_obj.get("trainColor") or "",
                "heart_rate_avg": hr.get("avg") if isinstance(hr, dict) else None,
                "heart_rate_max": hr.get("max") if isinstance(hr, dict) else None,
            }
        )

        for m in t.get("movements") or []:
            mname = m.get("name")
            rest = m.get("restTime")
            exetype = (m.get("exetype") or "").lower()
            is_cardio = exetype == "cardio" or bool(m.get("metrics"))
            part = body_part(mname, m.get("type"))
            for si, s in enumerate(m.get("sets") or [], 1):
                items = s.get("items")
                if items:
                    for it in items:
                        sub = it.get("set") or {}
                        rows.append(
                            {
                                "datestr": day,
                                "localid": t.get("localid"),
                                "title": t.get("title"),
                                "movement": it.get("name") or mname,
                                "superset": mname,
                                "movement_type": body_part(it.get("name"), m.get("type")),
                                "set_index": si,
                                "set_type": sub.get("setType") or s.get("setType") or "",
                                "kind": "strength",
                                "done": sub.get("done", s.get("done")),
                                "weight": sub.get("weight"),
                                "unit": sub.get("unit"),
                                "weight_kg": weight_in_kg(sub.get("weight"), sub.get("unit")),
                                "reps": sub.get("reps"),
                                "self_weight": sub.get("selfWeight"),
                                "duration_s": sub.get("time") or sub.get("duration_s"),
                                "rpe": sub.get("rpe"),
                                "comment": sub.get("comment") or sub.get("note"),
                                "rest_seconds": sub.get("restSeconds"),
                                "rest_target": rest,
                                "difficulty": m.get("difficulty"),
                            }
                        )
                    continue
                metrics = s.get("metrics") or {}
                # Apple Health exports arrive as pseudo-movements; they are not cardio.
                health_import = mname in {"TraditionalStrengthTraining", "AppleHealthWorkout", "FunctionalStrengthTraining"}
                cardio = (not health_import) and (is_cardio or bool(metrics)) and not (s.get("weight") or s.get("reps"))
                kind = "health" if health_import else ("cardio" if cardio else "strength")
                rows.append(
                    {
                        "datestr": day,
                        "localid": t.get("localid"),
                        "title": t.get("title"),
                        "movement": mname,
                        "superset": "",
                        "movement_type": part,
                        "set_index": si,
                        "set_type": s.get("setType") or "",
                        "kind": kind,
                        "done": s.get("done"),
                        "weight": s.get("weight"),
                        "unit": s.get("unit"),
                        "weight_kg": weight_in_kg(s.get("weight"), s.get("unit")),
                        "reps": s.get("reps"),
                        "self_weight": s.get("selfWeight"),
                        "duration_s": s.get("time") or s.get("duration_s"),
                        "rpe": s.get("rpe"),
                        "comment": s.get("comment") or s.get("note"),
                        "rest_seconds": s.get("restSeconds"),
                        "rest_target": rest,
                        "difficulty": m.get("difficulty"),
                        "distance": metrics.get("distance"),
                        "kcal": metrics.get("kcal") or metrics.get("calories"),
                        "avg_hr": metrics.get("avgHeartRate"),
                        "workout_time": metrics.get("workoutTime"),
                    }
                )
    return sessions, rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("start", nargs="?")
    ap.add_argument("end", nargs="?")
    ap.add_argument("--days", type=int, default=0, help="fetch the last N days up to today")
    ap.add_argument("--force", action="store_true", help="ignore cache and re-fetch")
    ap.add_argument("--offline", action="store_true", help="rebuild outputs from cache only, no network")
    ap.add_argument("--delay", type=float, default=DELAY)
    args = ap.parse_args()

    if args.days:
        end = dt.date.today()
        start = end - dt.timedelta(days=args.days - 1)
    elif args.start:
        start = dt.date.fromisoformat(args.start)
        end = dt.date.fromisoformat(args.end) if args.end else dt.date.today()
    else:
        ap.error("pass start [end] or --days N")

    if end < start:
        ap.error("end before start")

    print(f"range {start} .. {end} ({(end - start).days + 1} days)")

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    all_sessions: list[dict] = []
    all_rows: list[dict] = []
    days_with_data = 0
    errors: list[str] = []

    for d in daterange(start, end):
        day = d.isoformat()
        path = cache_path(day)
        cached = use_cache(path, d, force=args.force, offline=args.offline, today=dt.date.today())
        if path.exists() and d == dt.date.today() and not args.offline:
            print(f"  {day}  当天缓存可能缺少晚间训练，重新拉取", flush=True)
        if args.offline and not cached:
            continue
        try:
            if args.offline:
                body = json.loads(path.read_text(encoding="utf-8"))
            else:
                body = load_or_fetch(day, force=args.force or d == dt.date.today())
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{day}: {exc}")
            print(f"  {day}  ERROR {exc}", flush=True)
            continue
        trains = trains_of(body)
        sessions, rows = flatten_set(trains)
        all_sessions.extend(sessions)
        all_rows.extend(rows)
        if trains:
            days_with_data += 1
            print(
                f"  {day}  {len(trains)} train(s)  "
                + "; ".join(f"{(t.get('title') or '?')}({len(t.get('movements') or [])}动作)" for t in trains),
                flush=True,
            )
        else:
            print(f"  {day}  -" + ("  [cached]" if cached else ""), flush=True)
        if not cached:
            time.sleep(args.delay)

    # trains.jsonl
    with (DATA_DIR / "trains.jsonl").open("w", encoding="utf-8") as f:
        for s in all_sessions:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")

    # movements.csv
    fieldnames = [
        "datestr", "localid", "title", "movement", "superset", "movement_type",
        "set_index", "set_type", "kind",
        "done", "weight", "unit", "weight_kg", "reps", "self_weight", "duration_s", "rpe", "comment",
        "rest_seconds", "rest_target", "difficulty", "distance", "kcal", "avg_hr",
        "workout_time",
    ]
    with (DATA_DIR / "movements.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        for r in all_rows:
            w.writerow(r)

    done_sets = sum(1 for r in all_rows if r.get("done") in (True, "true", 1))
    summary = {
        "generated_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "range": {"start": start.isoformat(), "end": end.isoformat(), "days": (end - start).days + 1},
        "include_full_data": FULL,
        "days_with_training": days_with_data,
        "sessions": len(all_sessions),
        "sets": len(all_rows),
        "done_sets": done_sets,
        "movements_top": _top(all_rows),
        "errors": errors,
    }
    (DATA_DIR / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps({k: v for k, v in summary.items() if k != "movements_top"}, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


def _top(rows: list[dict], n: int = 15) -> list[dict]:
    counts: dict[str, int] = {}
    for r in rows:
        name = r.get("movement")
        if name:
            counts[name] = counts.get(name, 0) + 1
    return [{"movement": k, "sets": v} for k, v in sorted(counts.items(), key=lambda kv: -kv[1])[:n]]


if __name__ == "__main__":
    sys.exit(main())
