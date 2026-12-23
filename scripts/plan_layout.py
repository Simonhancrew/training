"""Compact GitHub plan tables and separate per-set records for the review."""
from collections import defaultdict
from html import escape
from itertools import groupby
import re
import xml.etree.ElementTree as ET

TABLE = '<table>'
TITLE = '<tr><th>动作</th><th>组次</th><th>重量 kg</th><th>次数 / 时长</th><th>RPE</th><th>休息</th></tr>'
LOG = '## 逐组记录'
LEGACY = '| 完成 | 动作 | 类型 | 组次 | 计划 kg | 次数或时长 | 目标 RPE | 休息 | 实做 kg | 实做次数或时长 | 实际 RPE |'


def review_path(path):
    if path.parents[1].name == 'weeks' and path.parents[2].name == 'plan':
        return path.parents[3] / 'report/weeks' / path.parent.name / (path.stem + '_review.md')
    return path.with_suffix('.review.md')


def table(rows):
    """Render adjacent sets with a single movement heading."""
    lines = [TABLE, TITLE]
    for name, group in groupby(rows, key=lambda c: c[1]):
        sets = list(group)
        for i, c in enumerate(sets):
            heading = '' if i else f'<th rowspan="{len(sets)}">{escape(name)}</th>'
            values = [c[2] + ' ' + c[3], *c[4:8]]
            lines.append('<tr>' + heading + ''.join(f'<td>{escape(v)}</td>' for v in values) + '</tr>')
    return lines + ['</table>']


def records(review):
    actual, extras = {}, defaultdict(list)
    sections = re.split('^' + re.escape(LOG) + r'[ \t]*$', review or '', flags=re.M)
    if len(sections) == 1:
        return actual, extras
    if len(sections) > 2:
        raise ValueError('复盘中有多个逐组记录区，请先按时段和组号合并')
    section = sections[1].split('\n## ', 1)[0]
    context = None
    for line in section.splitlines():
        match = re.fullmatch(r'### (\d{4}-\d\d-\d\d)｜(.+)', line)
        if match:
            context = match.groups()
        if not line.startswith('|') or line.startswith(('| 状态', '|---')):
            continue
        fields = [v.strip() for v in line.strip('|').split('|')]
        if not context or len(fields) != 7 or fields[0] not in ('[x]', '[-]', '[ ]'):
            raise ValueError('复盘记录格式错误 ' + line)
        mark, name, kind, number, *values = fields
        if not re.fullmatch(r'[1-9]\d*/[1-9]\d*', number):
            raise ValueError('复盘组次格式错误 ' + number)
        if mark == '[ ]' and not any(values):
            raise ValueError('未确认且无实做数据的组应省略')
        if kind.startswith('加练'):
            extras[(*context, name, kind[2:])].append([mark, name, kind[2:], number, '计划外', '—', '—', '—', *values])
        else:
            key = (*context, name, kind, number.split('/')[0])
            if key in actual:
                raise ValueError(f'复盘组次重复 {key}')
            actual[key] = (mark, values)
    return actual, extras


def expand(lines, review, start):
    """Use the existing full row model for validation and offline check-in."""
    actual, extras = records(review)
    result = []
    year = start.year
    lines_date = start.strftime("%m-%d")
    date = start.isoformat()
    context = None
    remaining = 0
    active = False
    for line in lines:
        match = re.match(r'## 周. (\d\d-\d\d)｜', line)
        if match:
            month_day = match[1]
            date = f'{year + int(month_day < lines_date)}-{month_day}'
        if line.startswith('### '):
            context = (date, line[4:])
        if line == TABLE:
            if active or not context:
                raise ValueError('表格缺少训练时段')
            active = True
            result.extend([LEGACY, '|' + '---|' * 11])
        elif line == '</table>':
            if not active or remaining:
                raise ValueError('跨行动作组数与表格不符')
            active = False
        elif not active:
            result.append(line)
        elif line != TITLE:
            try:
                tr = ET.fromstring(line)
            except ET.ParseError as exc:
                raise ValueError('训练表行格式错误 ' + line) from exc
            cells = list(tr)
            if not remaining:
                if not cells or cells[0].tag != 'th':
                    raise ValueError('动作首行缺少名称')
                heading = cells.pop(0)
                name = heading.text or ''
                remaining = int(heading.get('rowspan', '1'))
            if tr.tag != 'tr' or len(cells) != 5 or any(n.tag != 'td' for n in cells):
                raise ValueError('动作跨行数或字段错误 ' + line)
            remaining -= 1
            kind, number = (cells[0].text or '').split()
            index, count = map(int, number.split('/'))
            key = (*context, name, kind)
            mark, values = actual.pop((*key, str(index)), ('[ ]', ['', '', '']))
            extra = extras.get(key, [])
            fields = [mark, name, kind, f'{index}/{count+len(extra)}',
                      *(n.text or '' for n in cells[1:]), *values]
            result.append('| ' + ' | '.join(fields) + ' |')
            if index == count:
                for row in extras.pop(key, []):
                    result.append('| ' + ' | '.join(row) + ' |')
    if active or actual or extras:
        raise ValueError('表格未闭合或复盘记录未匹配到周计划')
    return result
