"""Build a local training review from daily caches and paired set logs."""
import datetime as dt
import json
import re
from collections import Counter, defaultdict

from fetch_trains import ROOT, flatten_set, trains_of
from plan_layout import TABLE, review_path
from report import fnum, is_done
from exercise_catalog import Catalog
from performance import inventory, strength, volume
from load_prescription import report as load_report
from week_checklist import WORK, parse


def cached(root, *, all_done=False):
    days, trains = set(), []
    for path in sorted((root / 'data').glob('????/??/??.json')):
        day = dt.date.fromisoformat('-'.join(path.with_suffix('').parts[-3:]))
        body = json.loads(path.read_text(encoding='utf8'))
        res = body.get('res')
        records = trains_of(body)
        meta = res if isinstance(res, dict) else {}
        if (body.get('success') is False or not isinstance(meta.get('trains', res), list)
                or meta.get('datestr', str(day)) != str(day) or meta.get('truncated')
                or meta.get('include_full_data') is False
                or any(t.get('truncated') or t.get('datestr') != str(day)
                       or any(m.get('truncated') for m in t['movements']) for t in records)):
            raise ValueError(f'请核对缓存日期、完整性和读取结果 {path}')
        days.add(day)
        trains.extend(records)
    if not days:
        raise ValueError('缺少每日缓存')
    done = [r for r in flatten_set(trains)[1] if is_done(r['done'])]
    return days, done if all_done else corrected_work_sets(root, done)


def work_sets(done):
    return [r for r in done if r['kind'] == 'strength' and r['set_type'].strip() != '热']


def corrected_work_sets(root, done):
    """Apply reviewed label fixes only to matching work sets, never to the cache."""
    rows = work_sets(done)
    path = root / 'report/movement-corrections.json'
    if not path.exists():
        return rows
    sessions = defaultdict(lambda: defaultdict(list))
    for i, row in enumerate(rows):
        sessions[row['datestr'], str(row['localid'])][row['movement']].append(i)
    seen = set()
    for patch in json.loads(path.read_text(encoding='utf8')):
        session = (patch['date'], str(patch['localid']))
        if session not in sessions:
            continue
        changes = patch['changes']
        def matches(change, field):
            group = sessions[session].get(change[field], [])
            return bool(group) and [[rows[i]['weight_kg'], fnum(rows[i]['reps'])] for i in group] == change['sets']
        if all(matches(c, 'to') for c in changes):
            continue  # the source has since been corrected
        if not all(matches(c, 'from') for c in changes):
            raise ValueError(f"动作更正与缓存不符，请核对 {patch['source']}")
        for change in changes:
            for i in sessions[session][change['from']]:
                if i in seen:
                    raise ValueError("同一工作组重复更正")
                seen.add(i)
                rows[i] = dict(rows[i], movement=change['to'])
    return rows


def history(days, rows, catalog=None):
    last = max(days)
    end = last - dt.timedelta(days=(last.weekday() + 1) % 7)
    windows = {n: end - dt.timedelta(days=7*n - 1) for n in (4, 8, 12)}
    catalog = catalog or Catalog()
    volume = defaultdict(Counter)
    unknown = Counter()
    lifts = defaultdict(list)
    for row in rows:
        day = dt.date.fromisoformat(row['datestr'])
        name = row['movement']
        weight = row['weight_kg']
        reps = fnum(row['reps'])
        if name in catalog.lifts and weight and weight > 0 and reps and reps.is_integer() and reps > 0:
            lifts[name, day].append((weight, int(reps), row['rpe'] or '—'))
        if not windows[12] <= day <= end:
            continue
        group = catalog.group(name)
        if not group:
            unknown[name] += 1
            continue
        for n, start in windows.items():
            if day >= start:
                volume[catalog.table[group].primary][n] += 1
    lines = ['# 训练趋势与执行复核', '',
             f'本地缓存 {min(days)} 至 {last}，共 {len(days)} 天。空白 RPE 保持未知。', '',
             '## 肌群工作组', '', f'截至 {end} 的完整日历周，按主计部位累计。未分类、准备和恢复记录另列。', '',
             '| 部位 | 4 周 | 8 周 | 12 周 |', '|---|---:|---:|---:|']
    coverage = [sum(start <= day <= end for day in days) for start in windows.values()]
    lines.append('| 缓存天数 | ' + ' | '.join(f'{v}/{7*n}' for v, n in zip(coverage, windows)) + ' |')
    for muscle in sorted({v.primary for v in catalog.table.values()}):
        lines.append(f'| {muscle} | ' + ' | '.join(str(volume[muscle][n]) for n in windows) + ' |')
    lines += ['', '缺日时只列已有记录。以下为 12 周内未计入的条目，动作归类需人工核对。', '',
              '、'.join(f'{k} × {v}' for k, v in unknown.most_common()) or '无', '',
              '## 主项趋势', '', '每个原始动作名按日期列出最重组，同重取次数较多的一组。深蹲深度、停顿与动作标准需另核。', '']
    for name in sorted({k[0] for k in lifts}):
        lines += [f'### {name}', '', '| 日期 | kg × 次 | RPE | 工作组数（有重量和次数） |', '|---|---:|---:|---:|']
        for key in sorted((k for k in lifts if k[0] == name), reverse=True):
            sets = lifts[key]
            kg, reps, rpe = max(sets, key=lambda s: s[:2])
            lines.append(f'| {key[1]} | {kg:g} × {reps} | {rpe} | {len(sets)} |')
        lines.append('')
    return lines


def over(target, actual):
    """Compare explicit upper limits only, leaving ambiguous loads unscored."""
    num = r'\d+(?:\.\d+)?'
    match = re.fullmatch(rf'(?:单手 |轻档起，)?≤?{num}(?:\s*(?:或|–|-|~|至)\s*{num})*(?:/手)?', target)
    value = re.fullmatch(rf'({num})(?:/手)?', actual)
    if match and value:
        return float(value[1]) > max(map(float, re.findall(num, target)))
    return None


def describe(key, rows):
    return ' '.join(key) + ' ' + '、'.join(
        f'{c[8] or "—"}×{c[9] or "—"} @{c[10] or "—"}' for c in rows)


def execution(entries):
    counts = Counter()
    events, follow = [], []
    sessions = defaultdict(lambda: defaultdict(list))
    last = {}
    for day, part, c in entries:
        if c[4] != '计划外':
            last[day, part, c[1], c[2]] = c[3]
    for day, part, c in entries:
        mark, name, kind, number, load, target_reps, effort, _, kg, reps, rpe = c
        if kind not in WORK:
            continue
        label = f'{day} {part} {name} {kind} {number.split("/")[0]}'
        extra = load == '计划外'
        if mark != '[x]':
            if mark == '[-]' and not extra:
                counts['跳过'] += 1
                events.append(f'- {label} 跳过')
            continue
        sessions[name][day, part].append(c)
        counts['加练' if extra else '计划内完成'] += 1
        if extra:
            events.append(f'- {label} 加练 {kg or "—"} × {reps or "—"}')
            continue
        if target_reps in ('1', '1次', '1 次') and fnum(reps) and fnum(reps) > 1:
            counts['单次改多次'] += 1
            events.append(f'- {label} 计划单次，实际 {reps} 次，不能作为单次样本')
        if over(load, kg):
            counts['超重'] += 1
            events.append(f'- {label} 重量 {kg} kg，目标 {load}')
        if effort.startswith('末组') and last[day, part, name, kind] != number:
            continue
        if over(effort.removeprefix('末组').strip(), rpe):
            counts['RPE 超标'] += 1
            events.append(f'- {label} RPE {rpe}，目标 {effort}')
    for name, by_session in sessions.items():
        items = list(by_session.items())
        for i, (key, sets) in enumerate(items):
            if not any(c[4] == '计划外' for c in sets):
                continue
            later = describe(*items[i+1]) if i+1 < len(items) else '待下次同名动作记录'
            follow.append(f'- {name}　{describe(key, sets)} → {later}')
    return ['## 计划执行偏差', '', '仅统计配对复盘逐组区已确认的抗阻组，正文另记的新动作不计入此处。单次改多次另列。重量和 RPE 只比较明确数值上限，两个指标可能重叠。超重表示高于表列值，需另核对允许加档的条件。', '',
            ' · '.join(f'{k} {counts[k]} 组' for k in ('计划内完成', '跳过', '加练', '超重', 'RPE 超标', '单次改多次')), '',
            *events, '', '## 加练后的表现', '', '按逐组复盘顺序列出加练当堂及下一堂同名动作的重量×次数 @RPE。结合器械、握法、睡眠和症状判断，无法单独归因于加练。', '',
            *(follow or ['暂无已确认加练。'])]


def build(root, sample=None):
    lines = history(*(sample or cached(root)))
    lines[2:2] = ['[力量档案](strength-profile.md) · [配重参考](load-prescription.md) · [周容量](volume-analysis.md) · [动作索引](exercise-history.md) · [关节反馈](../health/joint-history.md)', '']
    split = lines.index('## 主项趋势')
    entries, weeks = [], []
    for path in sorted((root / 'plan/weeks').glob('????/*_week??.md')):
        if TABLE not in path.read_text(encoding='utf8').splitlines() or not review_path(path).exists():
            continue
        weeks.append(path.stem)
        for day in parse(path)['days']:
            entries.extend((day['date'], part, c) for _, part, c in day['rows'])
    lines[split:split] = ['逐组复盘覆盖 ' + ('、'.join(weeks) or '暂无'), '', *execution(entries), '']
    return '\n'.join(lines) + '\n'


def generate(root):
    days, done = cached(root, all_done=True)
    rows = corrected_work_sets(root, done)
    catalog = Catalog()
    reports = {
        'training-trends': build(root, (days, rows, catalog)),
        'exercise-history': inventory(done, catalog),
        'strength-profile': strength(rows, catalog),
        'load-prescription': load_report(rows, catalog.barbell, max(days)),
        'volume-analysis': volume(days, rows, catalog),
    }
    folder = root / 'report/_generated'
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in reports.items():
        output = folder / (name + '.md')
        output.write_text(text, encoding='utf8')
        print(output)


if __name__ == '__main__':
    generate(ROOT)
