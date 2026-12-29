"""Read-only summaries of recorded movements. Preserve original exercise identities."""
from collections import Counter, defaultdict
import datetime as dt
from report import fnum
from load_prescription import epley


def source(date):
    return f"[{date}](../../data/{str(date).replace('-', '/')}.json)"


def inventory(done, catalog):
    counts = defaultdict(Counter)
    for row in done:
        counts[row['movement'] or '未命名'][row['datestr']] += 1
    years = sorted({d[:4] for dates in counts.values() for d in dates})
    lines = ['# 历史动作索引', '', f'{len(counts)} 个原名，共 {len(done)} 条已勾选记录，含热身、有氧和恢复。分类仅供索引，实际组数见[容量报告](volume-analysis.md)。', '',
             '| 训记原名 | 类别 | 主计 | 动作模式 | ' + ' | '.join(years) + ' | 合计 | 最近记录 |',
             '|---|---|---|---|' + '---:|' * len(years) + '---:|---|']
    for name, dates in sorted(counts.items(), key=lambda item: -item[1].total()):
        group = catalog.group(name)
        labels = [group, catalog.table[group].primary, catalog.details[group].pattern] if group else ['—']*3
        annual = Counter()
        for day, count in dates.items():
            annual[day[:4]] += count
        lines.append('| ' + ' | '.join([name, *labels, *(str(annual[y]) for y in years),
                                        str(dates.total()), source(max(dates))]) + ' |')
    return '\n'.join(lines) + '\n'


def best(sets):
    return max(sets, key=lambda s: (s[0], s[1], s[3]), default=None)


def show(s):
    if not s:
        return '—'
    w, reps, effort, day = s
    return f'{w:g}×{reps} @{effort}（{day}）'


def strength(rows, catalog):
    by_name = defaultdict(lambda: defaultdict(list))
    for row in rows:
        name = row['movement']
        if catalog.group(name):
            by_name[name][row['datestr'], row['localid']].append(row)
    lines = ['# 个人力量表现', '', '[本人确认的基线](../../docs/personal/training-profile.md) · [关节反馈](../health/joint-history.md) · [动作索引](exercise-history.md)', '',
             '按动作名和场次分开，已确认的工作组更正见[更正表](../movement-corrections.json)。每条为 kg × 次 @RPE，空值记为 —。带“辅助”的动作中重量表示助力，普通引体和双杠的重量栏需回查原始口径。各次数段取最高记录重量，同重取次数较多者。器械、握法、停顿和深度需回查原记录。', '',
             '仅明确的杠铃主项按当堂最重的 2–10 次组估算 e1RM（Epley），未按余力修正。单次实做和本人报告另看。自重、辅助和混合计重保留原值，不排重量纪录。', '',
             '“加重”仅指相邻课最重组同次数、两次都有 RPE 且后一次未升时的重量增加。“持平”统计最近连续同重同次且 RPE 相同的课间次数。数据不足时不判断停滞。', '']
    for name in sorted(by_name, key=lambda n: (n not in catalog.barbell, n)):
        sessions = by_name[name]
        group = catalog.group(name)
        info = catalog.details[group]
        mixed = not info.rank_weight or '辅助' in name
        lines += [f'## {name}', '', f'{group} · {info.pattern} · {info.load} · {len(sessions)} 场', '']
        all_sets, recent, tops = [], [], []
        for (date, _), sets in sorted(sessions.items(), key=lambda item: item[0][0]):
            valid, details = [], []
            for row in sets:
                kg, reps = row['weight_kg'], fnum(row['reps'])
                effort = row['rpe'] or '—'
                weight = f'{kg:g}' if kg is not None else '—'
                count = f'{reps:g}' if reps is not None else '—'
                details.append(f'{weight}×{count} @{effort}')
                if kg and kg > 0 and reps and reps.is_integer() and reps > 0:
                    valid.append((kg, int(reps), effort, date))
            all_sets.extend(valid)
            tops.append(best(valid))
            estimate = best(s for s in valid if 2 <= s[1] <= 10)
            value = f'{epley(estimate[0], estimate[1]):.1f}' if estimate and name in catalog.barbell else '—'
            recent.append(f'| {source(date)} | {"、".join(details)} | {value} |')
        if all_sets and not mixed:
            lines.append('最重记录 ' + show(best(all_sets)))
            lines += ['', '| 1–3 次 | 4–6 次 | 7–10 次 | 11 次及以上 |', '|---|---|---|---|',
                      '| ' + ' | '.join(show(best(s for s in all_sets if lo <= s[1] <= hi))
                                      for lo, hi in [(1, 3), (4, 6), (7, 10), (11, float('inf'))]) + ' |', '']
            if name in catalog.barbell:
                raised, same = '—', None
                for a, b in zip(tops, tops[1:]):
                    if not a or not b or a[1] != b[1] or None in (fnum(a[2]), fnum(b[2])):
                        same = None
                        continue
                    if b[0] > a[0] and float(b[2]) <= float(a[2]):
                        raised = f'{b[3]}（{a[0]:g} → {b[0]:g} kg）'
                    same = (same or 0) + 1 if b[0] == a[0] and float(b[2]) == float(a[2]) else 0
                lines += [f'最近可比加重 {raised} · 连续持平 {same if same is not None else "—"}', '']
        lines += ['| 最近四场 | 工作组（原记录） | 估算 e1RM kg |', '|---|---|---:|', *reversed(recent[-4:]), '']
    return '\n'.join(lines)


def volume(days, rows, catalog):
    end = max(days)
    current = end - dt.timedelta(days=end.weekday())
    start = current - dt.timedelta(weeks=12)
    weeks = defaultdict(list)
    for row in rows:
        day = dt.date.fromisoformat(row['datestr'])
        if start <= day <= end:
            weeks[day - dt.timedelta(days=day.weekday())].append((day, row))
    lines = ['# 每周训练量与连续负荷', '', f'截至 {end}。最近缓存所在周与之前 12 周。仅统计已勾选且归类的非热身力量组。缺日或未标记热身会影响比较。', '',
             '[统计口径](../../docs/exercises/exercise-requirements.md#实练分类与协同参与) · [反馈时间线](../health/joint-history.md)', '',
             '协同列是参与次数，不能与主计相加。连续日期只表示相邻两天训练涉及同一部位，跨周记在后一天。对照实际反馈判断恢复。', '']
    watched = defaultdict(set)
    blocks = []
    for index in range(13):
        monday = start + dt.timedelta(weeks=index)
        direct, secondary, intensity, pattern = (Counter() for _ in range(4))
        for day, row in weeks[monday]:
            key = catalog.group(row['movement'])
            if not key:
                continue
            info = catalog.details[key]
            direct[catalog.table[key].primary] += 1
            secondary.update(info.secondary)
            pattern[info.pattern] += 1
            watched[day].update(info.watch)
            rpe = fnum(row['rpe'])
            band = '未知' if rpe is None or not 0 < rpe <= 10 else (
                '≤6' if rpe <= 6 else '6–8' if rpe <= 8 else '>8')
            intensity[band] += 1
        span = [monday + dt.timedelta(days=i) for i in range(7)]
        overlaps = []
        for day in span:
            prev = day - dt.timedelta(days=1)
            common = watched[day] & watched[prev]
            if common:
                overlaps.append(f'{prev:%m-%d} → {day:%m-%d} ' + '、'.join(sorted(common)))
        block = [f'## {monday} 至 {span[-1]}', '',
                  f'缓存 {len(set(span) & days)}/7 天 · 主计 {direct.total()} 组 · '
                  f'RPE ≤6 / >6 至 8 / >8 / 未知为 {intensity["≤6"]} / {intensity["6–8"]} / {intensity[">8"]} / {intensity["未知"]} 组', '',
                  '| 部位 | 主计 | 协同 |', '|---|---:|---:|']
        block.extend(f'| {m} | {direct[m]} | {secondary[m]} |' for m in sorted(direct.keys() | secondary.keys()))
        block += ['', '动作模式　' + ('、'.join(f'{k} {v}' for k, v in pattern.most_common()) or '无记录'), '',
                  '连续训练日　' + ('。'.join(overlaps) or '未见相邻记录'), '']
        blocks.append(block)
    for block in reversed(blocks):
        lines.extend(block)
    return '\n'.join(lines)
