"""Validate a weekly prescription without network requests or template writes."""
import argparse
import datetime as dt
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import subprocess
import tempfile

from week_checklist import parse, WORK
from xunji_templates import validate as validate_templates

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / "docs/exercise-requirements.md"
RECOVERY = {
    "滚压": "滚压|泡沫轴", "拉伸": "拉伸|轻伸", "髋": "转髋|蚌式|髋外展|髋内收",
    "肩袖": "肩外旋|肩袖", "肩胛": "前锯肌|墙滑", "前臂": "前臂旋|翻掌",
    "足底": "足弓|短足|足趾", "脊柱": "开书|胸椎|猫牛", "踝": "踝背屈|抬脚尖", "单腿": "单腿", "核心": "死虫|鸟狗|抗旋|Pallof",
}


def rules():
    result = {}
    for line in RULES.read_text(encoding="utf8").splitlines():
        cells = [v.strip() for v in line.strip("|").split("|")]
        if len(cells) == 5 and cells[2].isdigit():
            key, muscle, minimum, days, words = cells
            if key in result or not words:
                raise ValueError("重复或空的动作规则 " + key)
            result[key] = (muscle, int(minimum), int(days), words.split("、"))
    if not {"平板", "俯卧撑", "双杠", "主要髋铰链", "蹲主项", "二头", "三头"} <= result.keys():
        raise ValueError("缺少动作规则")
    return result


def valid_rpe(value):
    if value in ("", "—", "未知", "轻松"):
        return True
    match = re.fullmatch(r"(?:末组\s*)?(?:[≤≥<>]|<=|>=)?\s*(\d+(?:\.\d+)?)(?:\s*[-–~至]\s*(\d+(?:\.\d+)?))?", value)
    return bool(match and 0 <= float(match[1]) <= float(match[2] or match[1]) <= 10)


def protected(data):
    # Extra sets change the displayed denominator, not the identity of a logged set.
    return Counter((d["date"], part, *cells[:3], cells[3].split("/")[0], *cells[4:])
                   for d in data["days"] for _, part, cells in d["rows"]
                   if cells[0] in ("[x]", "[-]"))


def previous_files(path, baseline):
    if baseline:
        yield parse(baseline)
    if not path.is_relative_to(ROOT) or not (ROOT / ".git").exists():
        return
    rel = path.relative_to(ROOT).as_posix()
    if subprocess.check_output(["git", "ls-tree", "--name-only", "HEAD", "--", rel], cwd=ROOT):
        original = subprocess.check_output(["git", "show", "HEAD:" + rel], cwd=ROOT)
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / path.name
            copy.write_bytes(original)
            from plan_layout import review_path
            ref = review_path(path).relative_to(ROOT).as_posix()
            review = ""
            if subprocess.check_output(["git", "ls-tree", "--name-only", "HEAD", "--", ref], cwd=ROOT):
                review = subprocess.check_output(["git", "show", "HEAD:" + ref], cwd=ROOT).decode("utf8")
            yield parse(copy, review)


def check(path, baseline=None, today=None):
    path = path.resolve()
    if not re.fullmatch(r"\d{4}-\d\d-\d\d_week\d{2}\.md", path.name):
        raise ValueError("正式文件名应为 YYYY-MM-DD_weekNN.md")
    directory = path.parent.parent if path.parent.name.isdigit() else path.parent
    if any(p.resolve() != path for p in directory.rglob(path.name[:10] + "*.md")):
        raise ValueError("同一周存在多个计划文件")
    if path.parent.name.isdigit() and path.parent.name != path.name[:4]:
        raise ValueError("目录年份必须与周一一致")
    data = parse(path)
    errors, warnings = [], {}
    today = today or dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date()
    monday = dt.date.fromisoformat(data["days"][0]["date"])
    if monday > today + dt.timedelta(days=1):
        warnings["提前排课"] = "尚未到上一周周日，除非本人明确要求，否则停止排课"
    elif monday > today and "上周日收尾已确认" not in data["lines"]:
        warnings["周日收尾"] = "确认周日已结束、全周已同步并完成复盘"
    for previous in previous_files(path, baseline):
        if protected(previous) - protected(data):
            errors.append("已完成或跳过的记录发生变化，请核对原处方与实际值")
    text = "\n".join(data["lines"])
    table = rules()
    counts, done = Counter(), Counter()
    by_day = defaultdict(Counter)
    arms = Counter()
    main_effort = defaultdict(list)
    hinges = set()
    recovery = []
    for index, day in enumerate(data["days"]):
        date = day["date"]
        ytwl = defaultdict(list)
        spine = set()
        started = set()
        for line, part, cells in day["rows"]:
            mark, name, kind = cells[:3]
            for value in (cells[6], cells[10]):
                if not valid_rpe(value):
                    errors.append(f"第 {line+1} 行 RPE 无效 {value}")
            if index == 2 and kind in ("恢复", "控制", "准备") and mark != "[-]":
                recovery.append(name)
            period = "晚间" if part.startswith("晚间") else "日间"
            if (mark != "[-]" and kind in ("准备", "恢复")
                    and re.search("猫牛|胸椎|开书|脊柱屈伸", name) and period not in started):
                spine.add(period)
            if kind == "热身" or kind in WORK:
                started.add(period)
            if kind in WORK and mark == "[ ]" and period not in spine:
                warnings[f"脊柱-{date}-{period}"] = "独立力量课升温后、负重前缺脊柱活动"
            letter = re.match(r"YTWL ([YTWL])(?: |$)", name)
            if letter and kind == "准备" and mark != "[-]":
                ytwl[period].append(letter[1])
            if kind not in WORK:
                continue
            group = next((k for k, (_, _, _, words) in table.items()
                          if any(w.casefold() in name.casefold() for w in words)), None)
            if group is None:
                errors.append(f"第 {line+1} 行未归类动作 {name}，补充动作表")
                continue
            muscle = table[group][0]
            if muscle in ("胸", "肩") and mark == "[ ]" and ytwl[period] != list("YTWL"):
                warnings[f"YTWL-{date}-{period}"] = "胸肩训练前按顺序单列 Y、T、W、L 四式准备"
            if mark == "[x]":
                done[muscle] += 1
            if data["compact"] and cells[4] == "计划外":
                continue
            counts[muscle] += 1
            if mark == "[-]" or (kind == "选做" and mark != "[x]"):
                continue
            by_day[group][date] += 1
            if group in ("二头", "三头"):
                arms[date, name] += 1
            if group in ("主要髋铰链", "地面硬拉"):
                hinges.add(name)
            if mark == "[ ]" and kind in ("工作", "顶组"):
                if group in ("蹲主项", "主要髋铰链", "地面硬拉", "推举", "平板"):
                    values = re.findall(r"\d+(?:\.\d+)?", cells[6])
                    if values:
                        main_effort[date, name].append(float(values[-1]))
            if cells[6] in ("—", "未知", "轻松") and mark == "[ ]":
                warnings["强度"] = "待练工作组缺目标 RPE"
        if by_day["蹲主项"][date] and (by_day["平板"][date] or by_day["上斜"][date]):
            warnings["蹲推分日"] = f"{date} 蹲与卧推同日"
    for group, (_, minimum, days, _) in table.items():
        freq = by_day[group].copy()
        if group == "主要髋铰链":
            freq.update(by_day["地面硬拉"])
        if sum(v >= minimum for v in freq.values()) < days:
            warnings[group] = f"要求至少 {days} 天，每次至少 {minimum} 组"
    for (date, name), targets in main_effort.items():
        if not 7.5 <= max(targets) <= 8.5:
            warnings["强度-" + name] = f"{date} 主项目标偏离 RPE 8，核实是否技术或减载课"
    if len(by_day["平板"]) > 2:
        warnings["平板频率"] = "平板卧推超过两天，复核推类恢复"
    for group in ("平板", "上斜", "双杠", "夹胸"):
        if any(v > 4 for v in by_day[group].values()):
            warnings[group] = "单次超过四组，复核胸部周量"
    if len(hinges) > 1 or len(by_day["主要髋铰链"].keys() | by_day["地面硬拉"].keys()) > 1:
        warnings["主拉频率"] = "多种或多日主拉，复核下背恢复"
    for (date, name), n in arms.items():
        if n < 4:
            warnings[name] = f"{date} 直接手臂训练只有 {n} 组"
    for group, pattern in RECOVERY.items():
        if not any(re.search(pattern, name) for name in recovery):
            warnings["恢复-" + group] = "周三缺少" + group
    if not re.search(r"90\s*分钟", data["days"][2]["title"] + " ".join(data["days"][2]["notes"])):
        warnings["恢复时长"] = "周三未注明约 90 分钟的可用时间"
    if data["days"][2]["counts"][0]:
        warnings["恢复日"] = "周三有抗阻工作组"
    if not any("篮球" in part or "投篮" in c[1] for _, part, c in data["days"][0]["rows"]):
        warnings["篮球"] = "周一未留篮球时段"
    control = sum(d["counts"][1] for d in data["days"])
    for label, actual in [("抗阻上限", sum(counts.values())), ("控制合计", control)]:
        values = re.findall(label + r"\s*(\d+)\s*组", text)
        if values != [str(actual)]:
            errors.append(f"{label} 应填写一次，实际逐行统计 {actual} 组")
    lines = re.findall(r"^部位上限 (.+)$", text, re.M)
    entries = re.findall(r"(\S+)=(\d+)", lines[0]) if len(lines) == 1 else []
    expected = {key: int(value) for key, value in entries}
    if (len(lines) != 1 or len(entries) != len(expected) or len(entries) != len(lines[0].split())
            or dict(counts) != expected):
        errors.append("部位上限与逐行统计不符，应为 " + " ".join(f"{k}={v}" for k,v in counts.items()))
    reasons = dict(re.findall(r"^- 例外 ([^｜\n]+)｜(.+)$", text, re.M))
    pending = [key for key in warnings if not reasons.get(key, "").strip()
               or "__" in reasons[key]]
    return errors, warnings, pending, counts, done


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("week", type=Path)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--payload", type=Path)
    parser.add_argument("--snapshot", type=Path)
    args = parser.parse_args()
    if bool(args.payload) != bool(args.snapshot):
        parser.error("--payload and --snapshot must be supplied together")
    try:
        errors, warnings, pending, counts, done = check(args.week, args.baseline)
        if args.payload:
            validate_templates(json.loads(args.payload.read_text(encoding="utf8")),
                               json.loads(args.snapshot.read_text(encoding="utf8")))
            print("训记请求及容量校验通过（离线）")
        else:
            print("未提供训记请求，未检查模板容量")
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    print("抗阻上限", sum(counts.values()), dict(counts))
    print("实际完成", sum(done.values()), dict(done))
    for error in errors:
        print("错误", error)
    for key, detail in warnings.items():
        print("待说明" if key in pending else "已说明", key, detail)
    return 1 if errors else 2 if pending else 0


if __name__ == "__main__":
    raise SystemExit(main())
