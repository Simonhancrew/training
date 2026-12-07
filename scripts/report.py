"""Build a human-readable summary from the cached Xunji data.

Reads report/_generated/trains.jsonl + report/_generated/movements.csv and writes:
    report/_generated/report.md     readable summary (coverage, volume trends, top lifts, PRs)
    report/_generated/stats.json    machine-readable aggregates
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "report" / "_generated"


def load() -> tuple[list[dict], list[dict]]:
    trains = [json.loads(l) for l in (DATA / "trains.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    with (DATA / "movements.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    return trains, rows


def fnum(v, default=None):
    try:
        if v in (None, ""):
            return default
        return float(v)
    except (TypeError, ValueError):
        return default


def is_done(v) -> bool:
    return str(v).strip().lower() in {"true", "1", "yes"}


def month_key(day: str) -> str:
    return day[:7]


def build(trains: list[dict], rows: list[dict]) -> tuple[str, dict]:
    done = [r for r in rows if is_done(r.get("done"))]
    days = sorted({t["datestr"] for t in trains if t.get("datestr")})
    months = sorted({month_key(d) for d in days})

    by_sid: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_sid[str(r.get("localid"))].append(r)

    rest_markers = sum(1 for t in trains if (t.get("title") or "").strip() == "休息日")
    health_imports = sum(
        1 for t in trains
        if t.get("movements") in {"AppleHealthWorkout", "TraditionalStrengthTraining"}
        or (t.get("movements") or "").startswith("TraditionalStrengthTraining")
    )
    placeholders = 0
    for t in trains:
        title = (t.get("title") or "").strip()
        if title == "休息日" or not t.get("set_count"):
            continue
        mine = by_sid.get(str(t.get("localid")), [])
        if not t.get("duration_min") and not any(is_done(r.get("done")) for r in mine):
            placeholders += 1
    sessions_performed = len(trains) - rest_markers - placeholders

    # volume per month (kg only), plus set count
    vol: dict[str, float] = defaultdict(float)
    sets_by_month: dict[str, int] = defaultdict(int)
    for r in done:
        w, reps = fnum(r.get("weight")), fnum(r.get("reps"))
        m = month_key(r["datestr"])
        sets_by_month[m] += 1
        if w and reps and (r.get("unit") or "kg").lower() == "kg":
            vol[m] += w * reps

    # per-movement stats: best weight, best est-1RM, total sets, last date
    mv: dict[str, dict] = defaultdict(lambda: {"sets": 0, "best_weight": 0.0, "best_e1rm": 0.0, "last": "", "reps_at_best": None})
    for r in done:
        name = r.get("movement") or "?"
        w, reps = fnum(r.get("weight")), fnum(r.get("reps"))
        s = mv[name]
        s["sets"] += 1
        if r.get("datestr", "") > s["last"]:
            s["last"] = r.get("datestr", "")
        if w and (r.get("unit") or "kg").lower() == "kg":
            if w > s["best_weight"]:
                s["best_weight"] = w
                s["reps_at_best"] = reps
            if reps and reps > 0:
                e1rm = w * (1 + reps / 30.0)  # Epley
                if e1rm > s["best_e1rm"]:
                    s["best_e1rm"] = e1rm

    top_by_sets = sorted(mv.items(), key=lambda kv: -kv[1]["sets"])
    cardio = [r for r in done if r.get("kind") == "cardio"]
    cardio_dist = sum(fnum(r.get("distance"), 0) or 0 for r in cardio)
    cardio_min = sum((fnum(r.get("workout_time"), 0) or fnum(r.get("duration_s"), 0) or 0) / 60 for r in cardio)

    rpes = [fnum(r.get("rpe")) for r in done]
    rpes = [x for x in rpes if x]
    hr_avg = [t.get("heart_rate_avg") for t in trains if t.get("heart_rate_avg")]

    weekly = defaultdict(float)
    for r in done:
        w, reps = fnum(r.get("weight")), fnum(r.get("reps"))
        if w and reps and (r.get("unit") or "kg").lower() == "kg" and r.get("datestr"):
            wk = dt.date.fromisoformat(r["datestr"]).isocalendar()
            weekly[f"{wk[0]}-W{wk[1]:02d}"] += w * reps

    stats = {
        "generated_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "first_day": days[0] if days else None,
        "last_day": days[-1] if days else None,
        "training_days": len(days),
        "sessions": len(trains),
        "sessions_performed": sessions_performed,
        "rest_markers": rest_markers,
        "health_imports": health_imports,
        "placeholders": placeholders,
        "sets_total": len(rows),
        "sets_done": len(done),
        "distinct_movements": len(mv),
        "total_tonnage_kg": round(sum(vol.values()), 1),
        "avg_sets_per_session": round(len(done) / len(trains), 1) if trains else 0,
        "rpe_avg": round(statistics.mean(rpes), 2) if rpes else None,
        "rpe_count": len(rpes),
        "cardio_sessions": len(cardio),
        "cardio_distance_total": round(cardio_dist, 2),
        "cardio_minutes_total": round(cardio_min, 1),
        "heart_rate_records": len(hr_avg),
        "by_month": [
            {"month": m, "days": sum(1 for d in days if month_key(d) == m), "sets": sets_by_month.get(m, 0), "tonnage_kg": round(vol.get(m, 0.0), 1)}
            for m in months
        ],
        "top_movements": [
            {"movement": k, "sets": v["sets"], "best_weight_kg": v["best_weight"], "best_e1rm_kg": round(v["best_e1rm"], 1), "last": v["last"]}
            for k, v in top_by_sets[:20]
        ],
        "weekly_tonnage_kg": dict(sorted(weekly.items())),
    }

    md = render(trains, done, stats)
    return md, stats


def render(trains: list[dict], done: list[dict], s: dict) -> str:
    L: list[str] = []
    L.append("# 训记训练数据汇总\n")
    L.append(f"生成时间：{s['generated_at']}　|　数据区间：{s['first_day']} → {s['last_day']}\n")
    L.append("## 总览\n")
    L.append("| 指标 | 值 |\n|---|---|")
    L.append(f"| 有训练的天数 | {s['training_days']} |")
    L.append(f"| 训练记录 / 实际执行 | {s['sessions']} / {s['sessions_performed']} |")
    L.append(f"| 其中：休息日标记 / 手表导入 / 计划占位 | {s['rest_markers']} / {s['health_imports']} / {s['placeholders']} |")
    L.append(f"| 组数（已勾选/总） | {s['sets_done']} / {s['sets_total']} |")
    L.append(f"| 平均每次训练组数 | {s['avg_sets_per_session']} |")
    L.append(f"| 不同动作数 | {s['distinct_movements']} |")
    L.append(f"| 累计容量 | {s['total_tonnage_kg']:,.0f} kg |")
    L.append(f"| 平均 RPE | {s['rpe_avg'] if s['rpe_avg'] is not None else '—'}（{s['rpe_count']} 组有记录） |")
    L.append(f"| 有氧记录 / 总距离 | {s['cardio_sessions']} 次 / {s['cardio_distance_total']} km（{s['cardio_minutes_total']:,.0f} 分钟） |")
    L.append("")

    L.append("## 按月训练量\n")
    L.append("| 月份 | 训练天数 | 组数 | 容量(kg) |\n|---|---|---|---|")
    for m in s["by_month"]:
        L.append(f"| {m['month']} | {m['days']} | {m['sets']} | {m['tonnage_kg']:,.0f} |")
    L.append("")

    L.append("## 动作排行（按组数）\n")
    L.append("| # | 动作 | 组数 | 最大重量 | 估算1RM | 最后训练 |\n|---|---|---|---|---|---|")
    for i, m in enumerate(s["top_movements"], 1):
        L.append(
            f"| {i} | {m['movement']} | {m['sets']} | "
            f"{m['best_weight_kg']:g} kg | {m['best_e1rm_kg']:g} kg | {m['last']} |"
        )
    L.append("")

    L.append("## 最近 15 次训练\n")
    L.append("| 日期 | 标题 | 动作 | 组数 | 时长 |\n|---|---|---|---|---|")
    for t in sorted(trains, key=lambda x: (x.get("datestr") or "", x.get("start") or 0))[-15:][::-1]:
        L.append(
            f"| {t.get('datestr')} | {t.get('title') or '—'} | {t.get('movements') or '—'} | "
            f"{t.get('set_count')} | {t.get('duration_min') or '—'} min |"
        )
    L.append("")
    return "\n".join(L)


def main() -> int:
    trains, rows = load()
    md, stats = build(trains, rows)
    (DATA / "report.md").write_text(md, encoding="utf-8")
    (DATA / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote report/_generated/report.md, report/_generated/stats.json ({stats['sessions']} sessions, {stats['sets_done']} sets)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
