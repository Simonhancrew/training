"""Validate a weekly prescription without network requests or template writes."""
import argparse
import datetime as dt
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import subprocess
import tempfile

from exercise_catalog import Catalog, classify
from week_checklist import parse, WORK
from xunji_templates import validate as validate_templates

ROOT = Path(__file__).resolve().parents[1]
RECOVERY = {
    "滚压": "滚压|泡沫轴", "拉伸": "拉伸|轻伸", "髋": "转髋|蚌式|髋外展|髋内收",
    "肩袖": "肩外旋|肩袖", "肩胛": "前锯肌|墙滑", "前臂": "前臂旋|翻掌",
    "足底": "足弓|短足|足趾", "脊柱": "开书|胸椎|猫牛", "踝": "踝背屈|抬脚尖", "单腿": "单腿", "核心": "死虫|鸟狗|抗旋|Pallof",
}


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


def check_layout(data, counts, errors, warnings):
    lines = data['lines']
    header = '| 日期 | 主题 | 抗阻组（含选做） | 控制组 |'
    start = lines.index(header) if header in lines else -1
    calendar = lines[start+1:start+9]
    if (start < 0 or len(calendar) != 8 or not re.fullmatch(r'\|(?:\s*:?-{3,}:?\s*\|){4}', calendar[0])
            or any(not re.match(r'\|\s*\d\d-\d\d\s*\|', row) for row in calendar[1:])):
        errors.append('周历表头、分隔行与七天预算必须连续')
    if any(line.strip() in ('## 周内调整与反馈', '## 逐组记录') for line in lines):
        errors.append('周内调整与逐组记录只能写入同周复盘')
    titles = set()
    for line in lines:
        if line.startswith('## '):
            titles.clear()
        elif line.startswith('### '):
            if line.strip() in titles:
                errors.append('同日时段重复：' + line[4:])
            titles.add(line.strip())
    intro = '\n'.join(lines[:start])
    for muscle, total in counts.items():
        for number in re.findall(r'(?:^|[\s，、；。])' + re.escape(muscle) + r'(?:部)? +(\d+) *组', intro):
            if int(number) != total:
                errors.append(f'周目标 {muscle} {number} 组与逐行上限 {total} 组不符')
    parts = list(dict.fromkeys(part for _, part, _ in data['days'][2]['rows']))
    stages = ['升温|有氧', '滚压|泡沫轴', '活动', '控制', '拉伸', '放松|呼吸']
    if len(parts) != len(stages) or not all(re.search(pattern, part) for pattern, part in zip(stages, parts)):
        warnings['恢复分段'] = '周三按升温、滚压、活动、控制、拉伸、呼吸放松分段'
    for day in data['days']:
        wrist = Counter(cells[1] for _, _, cells in day['rows'] if cells[2] == '准备' and
                        cells[1] in ('腕伸等长', '腕屈等长', '尺偏等长'))
        if wrist and (len(wrist) != 3 or set(wrist.values()) != {2}):
            warnings['腕部准备'] = '安排腕部等长时核对腕伸、腕屈、尺偏各 2 组'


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
    catalog = Catalog()
    table = catalog.table
    counts, done = Counter(), Counter()
    by_day = defaultdict(Counter)
    individual = Counter()
    main_effort = defaultdict(list)
    bench_singles = []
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
            group = classify(name, table)
            if group is None:
                errors.append(f"第 {line+1} 行未归类动作 {name}，核对 config/exercises.json")
                continue
            muscle = table[group].primary
            if muscle in ("胸", "肩") and mark == "[ ]" and ytwl[period] != list("YTWL"):
                warnings[f"YTWL-{date}-{period}"] = "胸肩训练前按顺序单列 Y、T、W、L 四式准备"
            if mark == "[x]":
                done[muscle] += 1
            if data["compact"] and cells[4] == "计划外":
                continue
            counts[muscle] += 1
            if group == "平板" and cells[5] in ("1", "1次", "1 次") and mark != "[-]":
                bench_singles.append(mark)
            if mark == "[-]" or (kind == "选做" and mark != "[x]"):
                continue
            by_day[group][date] += 1
            if group in catalog.per_exercise:
                individual[date, name, group] += 1
            if group in catalog.hinges:
                hinges.add(name)
            if mark == "[ ]" and kind in ("工作", "顶组"):
                if group in catalog.main_lifts:
                    values = re.findall(r"\d+(?:\.\d+)?", cells[6])
                    if values:
                        target = float(values[-1])
                        if cells[5] in ("1", "1次", "1 次"):
                            if not 7 <= target <= 8:
                                warnings[f"单次-{date}-{name}"] = "常规重单次目标 7–8，验收或减载需注明例外"
                        else:
                            main_effort[date, name].append(target)
            if cells[6] in ("—", "未知", "轻松") and mark == "[ ]":
                warnings["强度"] = "待练工作组缺目标 RPE"
        if by_day["蹲主项"][date] and (by_day["平板"][date] or by_day["上斜"][date]):
            warnings["蹲推分日"] = f"{date} 蹲与卧推同日"
    if len(bench_singles) > 1 and "[ ]" in bench_singles:
        warnings["卧推单次"] = "常规周只安排一次正式卧推单次，峰值试举须写明例外与停止条件"
    for group, (_, minimum, days, _) in table.items():
        freq = by_day[group].copy()
        if group == "内收":
            freq.update(by_day["哥本哈根"])
        if group == catalog.hinges[0]:
            for alternative in catalog.hinges[1:]:
                freq.update(by_day[alternative])
        if sum(v >= minimum for v in freq.values()) < days:
            warnings[group] = f"要求至少 {days} 天，每次至少 {minimum} 组"
    for (date, name), targets in main_effort.items():
        if not 7.5 <= max(targets) <= 8.5:
            warnings["强度-" + name] = f"{date} 主项目标偏离 RPE 8，核实是否技术或减载课"
    for group, limit in catalog.weekly.items():
        if "review_above_days" in limit and len(by_day[group]) > limit["review_above_days"]:
            warnings[group + "频率"] = f"{group}超过 {limit['review_above_days']} 天，复核恢复"
        if "review_above_sets" in limit and any(v > limit["review_above_sets"] for v in by_day[group].values()):
            warnings[group] = f"单次超过 {limit['review_above_sets']} 组，复核周量"
    if len(hinges) > 1 or len({day for group in catalog.hinges for day in by_day[group]}) > 1:
        warnings["主拉频率"] = "多种或多日主拉，复核下背恢复"
    for (date, name, group), n in individual.items():
        if n < table[group].minimum:
            warnings[name] = f"{date} {group}直接训练只有 {n} 组"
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
    if data['compact']:
        check_layout(data, counts, errors, warnings)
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
    print("逐组区已完成（含可匹配加练，未含正文另记动作）", sum(done.values()), dict(done))
    for error in errors:
        print("错误", error)
    for key, detail in warnings.items():
        print("待说明" if key in pending else "已说明", key, detail)
    return 1 if errors else 2 if pending else 0


if __name__ == "__main__":
    raise SystemExit(main())
