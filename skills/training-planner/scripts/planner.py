"""Offline intake checks and per-person weekly plans. Python 3.10+."""
import argparse
from collections import Counter
from datetime import date, timedelta
from hashlib import sha256
import json
from pathlib import Path

from layout import PAGE, table, records

WORK = {"工作", "顶组", "回退", "选做"}
KINDS = WORK | {"准备", "热身", "控制", "恢复"}
FIELDS = {
    "goal": "首要目标", "metric": "判断进步的指标", "baseline": "近期活动和训练经历",
    "limits": "身体与动作限制（没有也请明确）", "equipment": "场地和器械",
    "other_load": "固定运动或体力负荷（没有也请明确）", "unit": "计重方式或徒手",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def clean(value):
    return isinstance(value, str) and value.strip() and not any(c in value for c in "|\n\r<>")


def slot_key(item):
    require(isinstance(item, dict) and type(item.get("day")) is int and 1 <= item["day"] <= 7,
            "day 必须是 1 到 7 的整数")
    require(clean(item.get("slot")), "缺少有效时段名")
    require(type(item.get("minutes")) is int and item["minutes"] > 0, "时长应为正整数分钟")
    return item["day"], item["slot"]


def intake(profile):
    require(isinstance(profile, dict), "档案须为 JSON 对象")
    require(profile.get("adult") is True, "需确认属于成人一般训练范围")
    require(profile.get("screen") == "ready", "尚未确认适用范围或需要专业评估，暂缓排课")
    missing = [label for k, label in FIELDS.items() if not clean(profile.get(k))]
    require(not missing, "待咨询：" + "、".join(missing))
    slots = profile.get("slots")
    require(isinstance(slots, list) and slots, "请确认至少一个可用时段")
    available = {slot_key(item): item["minutes"] for item in slots}
    require(len(available) == len(slots), "时段重复")
    avoid = profile.get("avoid", [])
    require(isinstance(avoid, list) and all(clean(x) for x in avoid), "avoid 应为动作关键词数组")
    return available


def cycle_lines(cycle, start):
    if cycle is None:
        return []
    require(isinstance(cycle, dict) and all(clean(cycle.get(k)) for k in
            ("start", "model", "reason", "metric")), "补充周期起点、模型、理由和验收指标")
    first = date.fromisoformat(cycle["start"])
    require(first.isoformat() == cycle["start"] and first.weekday() == 0, "周期从周一开始")
    phases = cycle.get("phases")
    require(isinstance(phases, list) and phases, "需要周期阶段")
    cursor, timeline = first, []
    current = None
    for phase in phases:
        require(isinstance(phase, dict) and type(phase.get("weeks")) is int
                and phase["weeks"] > 0 and all(clean(phase.get(k)) for k in
                ("focus", "advance", "fallback")), "阶段需正整数周数、重点、通过条件和调整方案")
        require(phase["weeks"] <= (date.max - cursor).days // 7, "周期超出日期范围")
        end = cursor + timedelta(weeks=phase["weeks"])
        active = cursor <= start < end
        if active:
            current = phase["focus"]
        label = "本阶段" if active else "阶段"
        timeline.extend([f"{label} {cursor} 至 {end - timedelta(days=1)} · {phase['focus']}",
                         f"通过条件 · {phase['advance']}。未达时 · {phase['fallback']}", ""])
        cursor = end
    require(current is not None, "本周未包含在周期内")
    number = (start - first).days // 7 + 1
    total = (cursor - first).days // 7
    return [f"## 周期第 {number}/{total} 周", "", f"当前任务 · {current}", "",
            f"训练安排 · {cycle['model']}。{cycle['reason']}", "",
            f"验收 · {cycle['metric']}", "", *timeline]


def build(profile, week, review=""):
    available = intake(profile)
    start = date.fromisoformat(week["start"])
    require(start.weekday() == 0 and clean(week.get("focus")), "填写周一日期和本周重点")
    sessions = week.get("sessions")
    require(isinstance(sessions, list) and sessions, "需要训练时段")
    used = set()
    for item in sessions:
        key = slot_key(item)
        require(key in available and key not in used, "重复排课或超出可用时段")
        require(item["minutes"] <= available[key], "超过时段预算")
        require(clean(item.get("note")) and item.get("exercises"), "补充动作及调整说明")
        used.add(key)
    actual, extras = records(review)
    title = f"# {start} 训练周"
    intro = [title, "", week["focus"], "", *cycle_lines(week.get("cycle"), start),
             "| 日期 | 时段 | 分钟 | 抗阻组上限 | 控制组 |", "|---|---|---|---|---|"]
    lines, days = [], []
    for day, label in enumerate("一二三四五六日", 1):
        when = (start + timedelta(days=day-1)).isoformat()
        d = dict(date=when, title=f"周{label} {when[5:]}", rows=[], notes=[])
        days.append(d)
        lines += ["", "## " + d["title"]]
        parts = [item for item in sessions if item["day"] == day]
        if not parts:
            parts = [dict(slot="休息", minutes=0, note="不补课，记录恢复。",
                          exercises=[["休息", "恢复", 1, "—", "按需", "轻松", "按需"]])]
        for part in parts:
            slot = part["slot"]
            rows = []
            for block in part["exercises"]:
                require(isinstance(block, list) and len(block) == 7, "每个动作段须有七个字段")
                name, kind, count, load, reps, effort, rest = block
                require(all(clean(v) for v in (name, kind, load, reps, effort, rest)), "字段用非空单行文本")
                require(kind in KINDS and type(count) is int and count > 0, "类型或组数无效")
                require(not any(x.casefold() in name.casefold() for x in profile.get("avoid", [])),
                        "包含明确排除的动作：" + name)
                rows.extend([(name, kind, load, reps, effort, rest)] * count)
            total = Counter((n, k) for n, k, *_ in rows)
            index = Counter()
            targets = []
            d["notes"].append(slot + " · " + part["note"])
            lines += ["", "### " + slot, "", part["note"], ""]
            for name, kind, *dose in rows:
                pair = name, kind
                index[pair] += 1
                i, count = index[pair], total[pair]
                key = (when, slot, name, kind)
                mark, values = actual.pop((*key, str(i)), ("[ ]", ["", "", ""]))
                cells = [mark, name, kind, f"{i}/{count}", *dose, *values]
                targets.append(cells)
                d["rows"].append([len(lines), slot, cells])
                if i == count:
                    for extra in extras.pop(key, []):
                        d["rows"].append([len(lines), slot, extra])
            lines.extend(table(targets))
            work = sum(row[1] in WORK for row in rows)
            control = sum(row[1] == "控制" for row in rows)
            intro.append(f"| {when} | {slot} | {part['minutes']} | {work} | {control} |")
    require(not actual and not extras, "复盘中有无法匹配的组，请核对原处方")
    return dict(name=str(start), days=days, lines=intro+lines)


def render(profile, week, folder):
    require(profile.get("storage") == "local", "请先确认允许本地保存")
    intake(profile)
    start = date.fromisoformat(week["start"]).isoformat()
    target = folder / (start + ".md")
    log = target.with_suffix(".review.md")
    review = log.read_text(encoding="utf8") if log.exists() else ""
    data = build(profile, week, review)
    data["namespace"] = sha256(str(folder.resolve()).encode()).hexdigest()[:20]
    markdown = "\n".join(data["lines"]) + "\n"
    require(not target.exists() or target.read_text(encoding="utf8") == markdown,
            "同周已有不同处方。请先在副本核对并保护已打卡组")
    html = PAGE.replace("PAYLOAD", json.dumps(data, ensure_ascii=False).replace("<", r"\u003c"))
    folder.mkdir(parents=True, exist_ok=True)
    if not log.exists():
        log.write_bytes((Path(__file__).resolve().parents[1]/"assets/review.md").read_bytes())
    target.write_text(markdown, encoding="utf8")
    target.with_suffix(".html").write_text(html, encoding="utf8")
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "render"])
    parser.add_argument("profile", type=Path)
    parser.add_argument("week", type=Path, nargs="?")
    args = parser.parse_args()
    try:
        profile = json.loads(args.profile.read_text(encoding="utf-8-sig"))
        if args.action == "check":
            print("已登记可用时段", len(intake(profile)), "个，仍需人工复核")
        else:
            require(args.week is not None, "请提供周计划 JSON")
            week = json.loads(args.week.read_text(encoding="utf-8-sig"))
            print(render(profile, week, args.profile.parent))
    except (OSError, KeyError, ValueError, TypeError) as exc:
        parser.error(str(exc))
