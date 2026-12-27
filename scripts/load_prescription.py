"""Offline Epley estimates and conservative starting-load suggestions in kg."""
import argparse
from collections import defaultdict
from datetime import date
from decimal import Decimal, DecimalException
from math import isfinite
from statistics import median

from report import fnum


def validate(kg, reps, rpe=None):
    if not isfinite(kg) or kg <= 0 or type(reps) is not int or reps <= 0:
        raise ValueError("重量必须是正数，次数必须是正整数")
    if rpe is not None and not 6 <= rpe <= 10:
        raise ValueError("训记 RPE 范围为 6–10")


def epley(kg, reps):
    validate(kg, reps)
    return kg if reps == 1 else kg * (1 + reps / 30)


def adjusted(kg, reps, rpe):
    validate(kg, reps, rpe)
    if rpe is None or rpe == 6 or reps > 10:
        return None
    if reps == 1 and rpe == 10:
        return kg
    return kg * (1 + (reps + (10 - rpe)) / 30)


def reverse(reference, reps, rpe, step=2.5):
    validate(reference, reps, rpe)
    if not isfinite(step) or step <= 0 or rpe is None or rpe <= 6 or reps > 10:
        raise ValueError("反推要求 1–10 次、6 < RPE ≤ 10、正数档距")
    ref, increment = Decimal(str(reference)), Decimal(str(step))
    denominator = Decimal(40 + reps) - Decimal(str(rpe))
    exact = ref if reps == 1 and rpe == 10 else ref * 30 / denominator
    # Ignore only round-off from feeding a float estimate back into the inverse.
    rounded = ((exact / increment + Decimal("1e-10")) // 1) * increment
    if not rounded:
        raise ValueError("档距超过可用负荷")
    return float(exact), float(rounded)


def target_reps(reference, kg, rpe):
    validate(reference, 1, rpe)
    validate(kg, 1)
    if rpe is None or rpe <= 6:
        raise ValueError("目标 RPE 必须大于 6")
    if reference == kg and rpe == 10:
        return 1
    numerator = Decimal(str(reference)) * 30
    weight = Decimal(str(kg))
    count = (numerator - weight * (40 - Decimal(str(rpe)))) / weight
    if abs(count - count.to_integral_value()) < Decimal("1e-10"):
        count = count.to_integral_value()
    if not 1 <= count <= 10:
        raise ValueError("超出 1–10 次参考范围，请调整重量或目标，不强行完成")
    return int(count)


def quality(reps, rpe):
    if rpe is None:
        return "余力未知"
    if rpe == 6:
        return "底档，余力不明"
    if reps > 10:
        return "高次数，仅保留实做"
    if reps == 1:
        return "单次，单独记录"
    if 3 <= reps <= 6 and 7 <= rpe <= 9:
        return "优先参考"
    return "低可信，仅对照"


def observations(rows, barbell):
    """Rows are completed non-warm-up sets, in recorded order."""
    sessions = defaultdict(dict)
    for row in rows:
        if row.get("done") is False or row.get("set_type") == "热" or row.get("kind", "strength") != "strength":
            continue
        name = row["movement"]
        if name not in barbell or row.get("self_weight") or row.get("superset"):
            continue
        kg, reps, effort = (fnum(row[k]) for k in ("weight_kg", "reps", "rpe"))
        if not kg or not reps or not reps.is_integer():
            continue
        try:
            validate(kg, int(reps), effort)
        except ValueError:
            continue
        session = sessions[row["datestr"], row["localid"]]
        session.setdefault(name, []).append((kg, int(reps), effort))

    groups = defaultdict(list)
    for (day, _), session in sessions.items():
        for name, sets in session.items():
            peak = max(range(len(sets)), key=lambda j: sets[j][0])
            top = sets[peak]
            chosen = [("首个最重组", top)]
            lighter = next((z for z in sets[peak+1:] if z[0] < top[0]), None)
            if lighter:
                chosen.append(("首个降重组", lighter))
            for role, (kg, reps, effort) in chosen:
                band = "单次" if reps == 1 else "2次" if reps == 2 else "3–6次" if reps <= 6 else "7–10次" if reps <= 10 else "高次数"
                key = (name, "首个杠铃主项" if name == next(iter(session)) else "其他杠铃主项后", role, band)
                groups[key].append((day, kg, reps, effort))
    return groups


def assess(history, as_of, step=2.5):
    """Keep one observation per day. Never backfill missing effort with a target."""
    by_date = {}
    for row in history:
        if 0 <= (as_of - date.fromisoformat(row[0])).days < 56:
            by_date.setdefault(row[0], row)
    recent = [by_date[d] for d in sorted(by_date)[-4:]]
    usable = [x for x in recent if quality(x[2], x[3]) == "优先参考"]
    if not recent or len(usable) < 2 or recent[-1] not in usable:
        return "可比样本不足或最近一组不适用，暂不配重"
    values = [adjusted(*x[1:]) for x in usable]
    ref = median(values)
    change = values[-1] - values[0]
    summary = f"{len(values)} 天修正估值中位数 {ref:.1f} kg，首末差 {change:+.1f} kg"
    if len(recent) >= 3 and usable[-3:] == recent[-3:] and values[-3] > values[-2] > values[-1]:
        return summary + "。连续两次下降，复查疲劳、动作标准与其他运动，暂不加重"
    _, kg, reps, effort = recent[-1]
    _, suggested = reverse(ref, reps, 8, step)
    if effort > 8:
        return summary + "。上次超过 8，先降档或减次数"
    if suggested > kg and effort <= 7:
        candidate = min(suggested, kg + step)
        return summary + f"。恢复正常可试 {candidate:g} kg × {reps}，封顶 @8"
    return summary + f"。先复现 {kg:g} kg × {reps}，按热身调整"


def report(rows, barbell, as_of, step=2.5):
    lines = ["# 杠铃配重参考", "", f"截至 {as_of}，总重档距按 {step:g} kg 试算。"
             " [方法与局限](../../docs/methods/load-prescription.md)", "",
             "按原名、同场杠铃顺序、组别与次数段分别统计。每类展示最近四场。"
             "顺序和降重由日志推断，先核对停顿、深度、保护条件及恢复。单次不自动配重。"]
    for key, entries in sorted(observations(rows, barbell).items()):
        entries.sort(key=lambda x: x[0])
        lines += ["", "## " + " · ".join(key), "",
                  "| 日期 | kg × 次 | RPE | 原始 e1RM | 余力修正 | 参考等级 |",
                  "|---|---|---|---|---|---|"]
        for day, kg, reps, effort in entries[-4:]:
            raw = f"{epley(kg, reps):.1f}" if 2 <= reps <= 10 else "—"
            value = adjusted(kg, reps, effort)
            estimate = "—" if value is None or reps == 1 else f"{value:.1f}"
            lines.append(f"| [{day}](../../data/{day.replace('-', '/')}.json) | {kg:g} × {reps} | "
                         f"{effort or '—'} | {raw} | {estimate} | {quality(reps, effort)} |")
        lines += ["", assess(entries, as_of, step)]
    return "\n".join(lines) + "\n"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    for action in ("estimate", "reverse", "reps", "history"):
        parser = sub.add_parser(action)
        if action != "history":
            parser.add_argument("kg", type=float, help="实做重量或反推时的参考 e1RM")
            if action == "reps":
                parser.add_argument("load", type=float)
            else:
                parser.add_argument("reps", type=int)
            parser.add_argument("rpe", type=float, nargs="?" if action == "estimate" else None)
        if action in ("history", "reverse"):
            parser.add_argument("--step", type=float, default=2.5)
    args = cli.parse_args()
    try:
        if args.action == "estimate":
            kg, reps, effort = args.kg, args.reps, args.rpe
            value = adjusted(kg, reps, effort)
            print(quality(reps, effort))
            if 2 <= reps <= 10:
                print(f"Epley {epley(kg, reps):.1f} kg")
            elif reps == 1:
                print(f"成功单次 {kg:g} kg，是否极限需另核")
            if value is not None and not (reps == 1 and effort == 10):
                print(f"RIR 修正参考 {value:.1f} kg")
        elif args.action == "reps":
            count = target_reps(args.kg, args.load, args.rpe)
            print(f"理论参考 {count} 次（向下取整），达到目标 RPE 就收")
        elif args.action == "reverse":
            raw, load = reverse(args.kg, args.reps, args.rpe, args.step)
            print(f"理论 {raw:.2f} kg，向下取档 {load:g} kg，仅供试重")
            if args.reps == 1 or quality(args.reps, args.rpe) != "优先参考":
                print("低可信外推，不能代替同次数组实练或实测")
        else:
            from training_trends import ROOT, Catalog, cached
            if not isfinite(args.step) or args.step <= 0:
                raise ValueError("档距必须为正数")
            days, rows = cached(ROOT)
            dest = ROOT / "report/_generated/load-prescription.md"
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(report(rows, Catalog().barbell, max(days), args.step), encoding="utf8")
            print(dest)
    except (ValueError, DecimalException) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
