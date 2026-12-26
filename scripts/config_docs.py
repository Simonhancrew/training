"""Validate the four JSON files and check or refresh the Markdown reference."""
import argparse
from collections import Counter

from exercise_catalog import CONFIG, Catalog

DOCUMENT = CONFIG.parent / 'docs/exercises/exercise-requirements.md'


def join(items):
    return '、'.join(items) or '—'


def sections(catalog):
    weekly = ['| 项目 | 主计部位 | 每次最低组 | 最少天数 | 动作匹配词 |', '|---|---|---:|---:|---|']
    classification = ['| 项目 | 动作模式 | 协同部位 | 关注部位 | 仅统计用的历史别名 | 计重提示 |',
                      '|---|---|---|---|---|---|']
    totals = Counter()
    reminders = []
    for key, rule in catalog.table.items():
        weekly.append(f'| {key} | {rule.primary} | {rule.minimum} | {rule.days} | {join(rule.words)} |')
        info = catalog.details[key]
        aliases = join(alias for alias, group in catalog.aliases.items() if group == key)
        classification.append(f'| {key} | {info.pattern} | {join(info.secondary)} | {join(info.watch)} | {aliases} | {info.load} |')
        totals[rule.primary] += rule.minimum * rule.days
        for field, unit in [('review_above_days', '天/周'), ('review_above_sets', '组/次')]:
            if field in catalog.weekly[key]:
                reminders.append(f'{key}超过 {catalog.weekly[key][field]} {unit}')
    weekly += ['', f'按最低覆盖汇总，胸 {totals["胸"]} 组，背 {totals["背"]} 组。']
    review = [f'- 需要复核的频率和组数包括{join(reminders)}。',
              f'- 主项强度检查覆盖{join(catalog.main_lifts)}。{join(catalog.per_exercise)}按单个动作检查最低组数。',
              f'- 主拉以{catalog.hinges[0]}为基准，{join(catalog.hinges[1:])}可替代，专项验收仍分开。',
              f'- 不按重量排名的类别包括{join(k for k, v in catalog.details.items() if not v.rank_weight)}。名称含“辅助”也单列。',
              '', '| 器械或动作 | 计重方式 | 最小档 kg |', '|---|---|---:|']
    for name, model in catalog.models.items():
        step = model['increment_kg']
        review.append(f'| {name} | {model["load_basis"]} | {step if step is not None else "待确认"} |')
    return dict(weekly=weekly, classification=classification, review=review)


def render(original, catalog):
    for name, lines in sections(catalog).items():
        start, end = f'<!-- config:{name} -->', f'<!-- /config:{name} -->'
        if original.count(start) != 1 or original.count(end) != 1 or original.index(start) > original.index(end):
            raise ValueError('配置区块标记错误 ' + name)
        before, _, tail = original.partition(start)
        current, _, after = tail.partition(end)
        if '<!-- config:' in current or '<!-- /config:' in current:
            raise ValueError('配置区块不能嵌套')
        original = before + start + '\n\n' + '\n'.join(lines) + '\n\n' + end + after
    return original


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='刷新动作要求中的配置区块')
    args = parser.parse_args()
    try:
        catalog = Catalog()
        original = DOCUMENT.read_text(encoding='utf8')
        updated = render(original, catalog)
        if original != updated:
            if not args.write:
                parser.error('动作要求与配置不同步，请运行 python3 scripts/config_docs.py --write')
            DOCUMENT.write_text(updated, encoding='utf8')
        print(f'配置与文档一致，共 {len(catalog.table)} 类动作、{len(catalog.aliases)} 个历史别名、{len(catalog.models)} 项器械记录')
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
