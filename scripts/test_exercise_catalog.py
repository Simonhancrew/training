"""Regression checks for JSON configuration, reference tables and consumer behavior."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from config_docs import DOCUMENT, render
from exercise_catalog import CONFIG, Catalog, classify
from performance import strength


class ConfigTests(unittest.TestCase):
    def test_hammer_back_machines_are_distinct(self):
        catalog = Catalog()
        for name, category in [('悍马全肩伸下拉', '悍马全肩伸下拉'), ('悍马机大剪刀', '大剪刀'),
                               ('绳索直臂下压', '直臂下压'), ('悍马机划船', '悍马划船'),
                               ('中距对握下拉', '高位下拉')]:
            with self.subTest(name=name):
                self.assertEqual(classify(name, catalog.table), category)
                self.assertEqual(catalog.group(name), category)
                self.assertEqual(catalog.table[category].primary, '背')

    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for source in CONFIG.glob('*.json'):
            shutil.copy(source, self.folder)

    def edit(self, filename, update):
        path = self.folder / (filename + '.json')
        obj = json.loads(path.read_text(encoding='utf8'))
        update(obj)
        path.write_text(json.dumps(obj), encoding='utf8')

    def test_reference_is_current(self):
        doc = DOCUMENT.read_text(encoding='utf8')
        self.assertEqual(render(doc, Catalog()), doc)
        self.assertEqual(render(doc + '附注', Catalog()), doc + '附注')
        with self.assertRaises(ValueError):
            render(doc.replace('<!-- /config:weekly -->', ''), Catalog())

    def test_duplicate_json_key(self):
        (self.folder / 'movement-aliases.json').write_text('{"a":"平板","a":"上斜"}', encoding='utf8')
        with self.assertRaisesRegex(ValueError, '重复键'):
            Catalog(self.folder)

    def test_match_order(self):
        self.edit('exercises', lambda data: data.reverse())
        with self.assertRaisesRegex(ValueError, '覆盖'):
            Catalog(self.folder)

    def test_missing_category(self):
        self.edit('training-rules', lambda data: data['weekly'].pop('双杠'))
        with self.assertRaisesRegex(ValueError, '双杠'):
            Catalog(self.folder)

    def test_bad_threshold(self):
        self.edit('training-rules', lambda data: data['weekly']['平板'].update(min_days=3))
        with self.assertRaisesRegex(ValueError, '冲突'):
            Catalog(self.folder)

    def test_alias_cannot_change_prescription(self):
        self.edit('movement-aliases', lambda data: data.update({'历史变式': '上斜'}))
        catalog = Catalog(self.folder)
        self.assertEqual(catalog.group('历史变式'), '上斜')
        self.assertIsNone(classify('历史变式', catalog.table))

    def test_invalid_increment(self):
        self.edit('equipment', lambda data: data['models']['杠铃'].update(increment_kg=-1))
        with self.assertRaisesRegex(ValueError, 'increment_kg'):
            Catalog(self.folder)

    def test_unknown_profile(self):
        self.edit('exercises', lambda data: data[0].update(equipment='unknown'))
        with self.assertRaisesRegex(ValueError, '未知计重'):
            Catalog(self.folder)

    def test_weight_policy(self):
        self.edit('equipment', lambda data: data['profiles']['handle'].update(rank_weight=False))
        row = dict(movement='坐姿划船', datestr='2026-12-21', localid=1, weight_kg=80, reps=7, rpe=7)
        self.assertNotIn('最重记录', strength([row], Catalog(self.folder)))

    def test_mixed_load_cannot_be_a_barbell_lift(self):
        self.edit('equipment', lambda data: data['barbell_lifts'].append('引体向上'))
        with self.assertRaisesRegex(ValueError, '混合计重'):
            Catalog(self.folder)
