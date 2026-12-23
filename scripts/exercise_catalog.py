"""Single configuration reader for prescription checks, history and documentation."""
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
from typing import NamedTuple

CONFIG = Path(__file__).resolve().parents[1] / 'config'


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'重复键 {key}')
        result[key] = value
    return result


def read(folder, name, expected=dict):
    path = folder / (name + '.json')
    try:
        value = json.loads(path.read_text(encoding='utf8'), object_pairs_hook=unique)
    except (OSError, ValueError) as exc:
        raise ValueError(f'{path}: {exc}') from exc
    if not isinstance(value, expected) or not value:
        raise ValueError(f'{path} 类型错误或为空')
    return value


def fields(obj, required, label, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError(f'{label} 字段缺失或多余，应含 {required}')


def text(value):
    if (not isinstance(value, str) or not value.strip() or value != value.strip()
            or any(c in value for c in '|\n\r')):
        raise ValueError(f'无效文本 {value!r}')
    return value


def names(values, label, *, allow_empty=False):
    if not isinstance(values, list) or not (values or allow_empty):
        raise ValueError(f'{label} 应为列表')
    if len({text(v).casefold() for v in values}) != len(values):
        raise ValueError(f'{label} 重复')
    return tuple(values)


class Rule(NamedTuple):
    primary: str
    minimum: int
    days: int
    words: tuple


@dataclass(frozen=True)
class Details:
    pattern: str
    secondary: tuple
    watch: tuple
    load: str
    rank_weight: bool


def classify(name, table):
    folded = name.casefold()
    return next((key for key, rule in table.items()
                 if any(word.casefold() in folded for word in rule.words)), None)


class Catalog:
    def __init__(self, folder=CONFIG):
        exercises = read(folder, 'exercises', list)
        self.aliases = read(folder, 'movement-aliases')
        equipment = read(folder, 'equipment')
        fields(equipment, ['profiles', 'models', 'barbell_lifts', 'trend_only'], 'equipment')
        self.models = equipment['models']
        profiles = equipment['profiles']
        if not isinstance(profiles, dict) or not isinstance(self.models, dict):
            raise ValueError('equipment 中的 profiles 和 models 必须是对象')
        for key, profile in profiles.items():
            fields(profile, ['note', 'rank_weight'], text(key))
            text(profile['note'])
            if type(profile['rank_weight']) is not bool:
                raise ValueError(f'{key} rank_weight 必须为布尔值')
        for model, spec in self.models.items():
            fields(spec, ['load_basis', 'increment_kg'], text(model))
            text(spec['load_basis'])
            inc = spec['increment_kg']
            if inc is not None and (type(inc) not in (int, float) or not math.isfinite(inc) or inc <= 0):
                raise ValueError(f'{model} increment_kg 应为正数或 null')

        policy = read(folder, 'training-rules')
        fields(policy, ['weekly', 'main_lifts', 'per_exercise', 'hinges'], 'training-rules')
        self.weekly = policy['weekly']
        if not isinstance(self.weekly, dict):
            raise ValueError('weekly 必须是对象')
        self.table, self.details = {}, {}
        for item in exercises:
            fields(item, ['name', 'primary', 'match', 'equipment', 'secondary', 'pattern', 'watch'], 'exercises')
            key = text(item['name'])
            if key in self.table or key not in self.weekly:
                raise ValueError(f'重复动作或缺少周规则 {key}')
            limit = self.weekly[key]
            fields(limit, ['min_sets', 'min_days'], key, ['review_above_sets', 'review_above_days'])
            if any(type(n) is not int or n < 0 for n in limit.values()):
                raise ValueError(f'{key} 频率和组数应为非负整数')
            minimum, days = limit['min_sets'], limit['min_days']
            if (days > limit.get('review_above_days', 7) or limit.get('review_above_days', 7) > 7
                    or minimum > limit.get('review_above_sets', minimum) or (days and not minimum)):
                raise ValueError(f'{key} 频率或组数冲突')
            words = names(item['match'], key)
            self.table[key] = Rule(text(item['primary']), minimum, days, words)
            for word in words:
                if classify(word, self.table) != key:
                    raise ValueError(f'{key} 匹配词被前项覆盖 {word}')
            profile = profiles.get(text(item['equipment']))
            if not profile:
                raise ValueError(f'{key} 未知计重方式 {item["equipment"]}')
            self.details[key] = Details(text(item['pattern']), names(item['secondary'], key, allow_empty=True),
                                        names(item['watch'], key), profile['note'], profile['rank_weight'])
        unused = profiles.keys() - {item['equipment'] for item in exercises}
        if unused:
            raise ValueError(f'未使用的计重配置 {sorted(unused)}')
        if self.weekly.keys() != self.table.keys() or not {'平板', '上斜', '蹲主项'} <= self.table.keys():
            raise ValueError('周规则与动作分类未配对或缺少蹲推分类')
        muscles = {rule.primary for rule in self.table.values()}
        for key, info in self.details.items():
            if not set(info.secondary) <= muscles - {self.table[key].primary}:
                raise ValueError(f'{key} 协同部位未知或重复主计')
        for alias, key in self.aliases.items():
            if text(key) not in self.table:
                raise ValueError(f'{alias} 未知类别 {key}')
            text(alias)
        self.main_lifts = names(policy['main_lifts'], 'main_lifts')
        self.per_exercise = names(policy['per_exercise'], 'per_exercise')
        self.hinges = names(policy['hinges'], 'hinges')
        if not set(self.main_lifts + self.per_exercise + self.hinges) <= self.table.keys():
            raise ValueError('training-rules 引用了未知类别')
        self.barbell = set(names(equipment['barbell_lifts'], 'barbell_lifts'))
        self.lifts = self.barbell.union(names(equipment['trend_only'], 'trend_only', allow_empty=True))
        if self.barbell.intersection(equipment['trend_only']):
            raise ValueError('估算与仅展示的动作不能重叠')
        if any(not self.group(name) for name in self.lifts):
            raise ValueError('主项趋势包含未归类动作')
        if any('辅助' in name or not self.details[self.group(name)].rank_weight for name in self.barbell):
            raise ValueError('助力或混合计重动作不能用于杠铃估算')

    def group(self, name):
        if not name or re.search('拉伸|松解|准备|热身|控制|激活|放松', name):
            return None
        return self.aliases.get(name) or classify(name, self.table)
