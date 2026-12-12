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

from fetch_trains import weight_in_kg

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


def week_key(day: str) -> str:
    year, week, _ = dt.date.fromisoformat(day).isocalendar()
    return f"{year}-W{week:02d}"


def build(trains: list[dict], rows: list[dict]) -> tuple[str, dict]:
    done = [r for r in rows if is_done(r.get("done"))]
    strength_done = [row for row in done if row.get("kind") == "strength"]
    work_sets = [row for row in strength_done if (row.get("set_type") or "").strip() != "热"]
    work_by_session = Counter(str(row.get("localid")) for row in work_sets)
    days = sorted({t["datestr"] for t in trains if t.get("datestr")})
    months = sorted({month_key(d) for d in days})

    by_sid: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_sid[str(r.get("localid"))].append(r)

    rest_markers = sum(1 for t in trains if (t.get("title") or "").strip() == "休息日")
    health_imports = len({row.get("localid") for row in done if row.get("kind") == "health"})
    placeholders = 0
    for t in trains:
        title = (t.get("title") or "").strip()
        if title == "休息日" or not t.get("set_count"):
            continue
        mine = by_sid.get(str(t.get("localid")), [])
        if not t.get("duration_min") and not any(is_done(r.get("done")) for r in mine):
            placeholders += 1
    sessions_performed = len(trains) - rest_markers - placeholders

    vol: dict[str, float] = defaultdict(float)
    sets_by_month: dict[str, int] = defaultdict(int)
    sets_by_week = Counter()
    weekly = defaultdict(float)
    movements = defaultdict(lambda: {
        "sets": 0, "best_weight_kg": None, "best_reps": None,
        "best_e1rm_kg": 0.0, "last": "", "latest_weight_kg": None, "latest_reps": None,
    })
    for row in work_sets:
        day = row["datestr"]
        month, week = month_key(day), week_key(day)
        sets_by_month[month] += 1
        sets_by_week[week] += 1
        if "weight_kg" in row:
            weight = fnum(row["weight_kg"])
        else:
            weight = weight_in_kg(row.get("weight"), row.get("unit"))
        reps = fnum(row.get("reps"))
        movement = movements[row.get("movement") or "?"]
        movement["sets"] += 1
        if day > movement["last"]:
            movement.update(last=day, latest_weight_kg=None, latest_reps=None)
        if weight is None or weight < 0:
            continue
        performance = weight, reps or 0
        best = movement["best_weight_kg"]
        if best is None or performance > (best, movement["best_reps"] or 0):
            movement.update(best_weight_kg=weight, best_reps=reps)
        latest = movement["latest_weight_kg"]
        if day == movement["last"] and (latest is None or performance > (latest, movement["latest_reps"] or 0)):
            movement.update(latest_weight_kg=weight, latest_reps=reps)
        if weight > 0 and reps and reps > 0:
            vol[month] += weight * reps
            weekly[week] += weight * reps
            movement["best_e1rm_kg"] = max(movement["best_e1rm_kg"], weight * (1 + reps / 30.0))

    top_by_sets = sorted(movements.items(), key=lambda item: -item[1]["sets"])
    cardio = [r for r in done if r.get("kind") == "cardio"]
    cardio_dist = sum(fnum(r.get("distance"), 0) or 0 for r in cardio)
    cardio_min = sum((fnum(r.get("workout_time"), 0) or fnum(r.get("duration_s"), 0) or 0) / 60 for r in cardio)

    rpes = [fnum(row.get("rpe")) for row in work_sets]
    rpes = [value for value in rpes if value is not None]
    hr_avg = [t.get("heart_rate_avg") for t in trains if t.get("heart_rate_avg")]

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
        "work_sets": len(work_sets),
        "warmup_sets": len(strength_done) - len(work_sets),
        "distinct_movements": len(movements),
        "total_tonnage_kg": round(sum(vol.values()), 1),
        "avg_sets_per_session": round(len(work_sets) / len(work_by_session), 1) if work_by_session else 0,
        "rpe_avg": round(statistics.mean(rpes), 2) if rpes else None,
        "rpe_count": len(rpes),
        "cardio_sessions": len({row.get("localid") for row in cardio}),
        "cardio_distance_total": round(cardio_dist, 2),
        "cardio_minutes_total": round(cardio_min, 1),
        "heart_rate_records": len(hr_avg),
        "by_month": [
            {"month": m, "days": sum(1 for d in days if month_key(d) == m), "sets": sets_by_month.get(m, 0), "tonnage_kg": round(vol.get(m, 0.0), 1)}
            for m in months
        ],
        "by_week": [{"week": week, "sets": sets_by_week[week]} for week in sorted({week_key(day) for day in days})],
        "top_movements": [
            {"movement": name, **summary, "best_e1rm_kg": round(summary["best_e1rm_kg"], 1)}
            for name, summary in top_by_sets[:20]
        ],
        "weekly_tonnage_kg": dict(sorted(weekly.items())),
    }

    md = render(trains, work_by_session, stats)
    return md, stats


def format_lift(weight: float | None, reps: float | None) -> str:
    if weight is None:
        return "—"
    weight_text = f"{weight:.4g} kg"
    return weight_text if reps is None else f"{weight_text} × {reps:g}"


def render(trains: list[dict], work_by_session: Counter, s: dict) -> str:
    L: list[str] = []
    L.append("# 训记训练数据汇总\n")
    L.append(f"生成时间：{s['generated_at']}　|　数据区间：{s['first_day']} → {s['last_day']}\n")
    L.append("## 总览\n")
    L.append("| 指标 | 值 |\n|---|---|")
    L.append(f"| 有训练的天数 | {s['training_days']} |")
    L.append(f"| 训练记录 / 实际执行 | {s['sessions']} / {s['sessions_performed']} |")
    L.append(f"| 其中：休息日标记 / 手表导入 / 计划占位 | {s['rest_markers']} / {s['health_imports']} / {s['placeholders']} |")
    L.append(f"| 记录条目（已勾选/总） | {s['sets_done']} / {s['sets_total']} |")
    L.append(f"| 力量工作组 / 已完成热身组 | {s['work_sets']} / {s['warmup_sets']} |")
    L.append(f"| 平均每场力量训练的工作组 | {s['avg_sets_per_session']} |")
    L.append(f"| 不同动作数 | {s['distinct_movements']} |")
    L.append(f"| 累计容量 | {s['total_tonnage_kg']:,.0f} kg |")
    L.append(f"| 平均 RPE | {s['rpe_avg'] if s['rpe_avg'] is not None else '—'}（{s['rpe_count']} 组有记录） |")
    L.append(f"| 有氧记录 / 总距离 | {s['cardio_sessions']} 次 / {s['cardio_distance_total']} km（{s['cardio_minutes_total']:,.0f} 分钟） |")
    L.append("")

    L.append("## 按月训练量\n")
    L.append("| 月份 | 训练天数 | 力量工作组 | 负重量合计（kg × 次） |\n|---|---|---|---|")
    for m in s["by_month"]:
        L.append(f"| {m['month']} | {m['days']} | {m['sets']} | {m['tonnage_kg']:,.0f} |")
    L.append("")

    L.append("## 每周力量工作组\n")
    L.append("| ISO 周 | 力量工作组 |\n|---|---:|")
    for week in s["by_week"]:
        L.append(f"| {week['week']} | {week['sets']} |")
    L.append("")

    L.append("## 动作排行（按组数）\n")
    L.append("| # | 动作 | 工作组 | 最重组 | 最近一天最重组 | 估算1RM | 最后训练 |\n|---|---|---|---|---|---|---|")
    for i, m in enumerate(s["top_movements"], 1):
        best = format_lift(m["best_weight_kg"], m["best_reps"])
        latest = format_lift(m["latest_weight_kg"], m["latest_reps"])
        L.append(
            f"| {i} | {m['movement']} | {m['sets']} | {best} | {latest} | "
            f"{format_lift(m['best_e1rm_kg'] or None, None)} | {m['last']} |"
        )
    L.append("")

    L.append("## 最近 15 次训练\n")
    L.append("| 日期 | 标题 | 动作 | 力量工作组 | 时长 |\n|---|---|---|---|---|")
    for t in sorted(trains, key=lambda x: (x.get("datestr") or "", x.get("start") or 0))[-15:][::-1]:
        L.append(
            f"| {t.get('datestr')} | {t.get('title') or '—'} | {t.get('movements') or '—'} | "
            f"{work_by_session[str(t.get('localid'))]} | {t.get('duration_min') or '—'} min |"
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
