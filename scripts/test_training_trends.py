import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

from training_trends import cached, execution, history, over


class TrendsTests(unittest.TestCase):
    def test_numeric_limits(self):
        self.assertTrue(over('轻档起，≤68', '75'))
        self.assertTrue(over('7.5/手', '10'))
        self.assertFalse(over('90 或 92.5', '92.5'))
        self.assertFalse(over('7–8', '8'))
        self.assertIsNone(over('助力 20', '30'))
        self.assertIsNone(over('比 75 低一档', '75'))
        self.assertIsNone(over('≤7', ''))

    def test_windows_and_lifts(self):
        def row(day, name, comment=''):
            return dict(datestr=day, movement=name, comment=comment, weight_kg=80,
                        reps='5.', rpe='')
        rows = [row('2026-12-21', '杠铃卧推'), row('2026-12-20', '杠铃卧推', '热身顺畅可加重'),
                row('2026-11-22', '杠铃罗马尼亚硬拉', '控制下放'), row('2026-10-01', '宽距下拉'),
                row('2026-12-20', '未知动作')]
        text = '\n'.join(history({dt.date(2026, 12, 23)}, rows))
        for item in ['| 胸 | 1 | 1 | 1 |', '| 腘绳肌 | 0 | 1 | 1 |', '| 背 | 0 | 0 | 1 |',
                     '未知动作 × 1', '2026-12-21 | 80 × 5 | —', '0/28']:
            self.assertIn(item, text)

    def test_extra_and_next_session(self):
        def entry(day, number, target='80', mark='[x]'):
            return day, '午间', [mark, '卧推', '工作', number, target, '5', '末组 ≤7',
                                 '2 分钟', '80', '5', '8']
        text = '\n'.join(execution([entry('周一', '1/3'), entry('周一', '2/3'),
            entry('周一', '3/3', '计划外'), entry('周四', '1/1', mark='[-]'),
            entry('周五', '1/1', mark='[ ]'), entry('周六', '1/1')]))
        self.assertIn('计划内完成 3 组 · 跳过 1 组 · 加练 1 组 · 超重 0 组 · RPE 超标 2 组', text)
        self.assertIn('→ 周六 午间 80×5 @8', text)

    def test_multiple_load_options_and_reps(self):
        self.assertTrue(over("95 或 97.5 或 100", "102.5"))
        self.assertFalse(over("95 或 97.5 或 100", "100"))
        row = ["[x]", "卧推", "顶组", "1/1", "95 或 97.5 或 100", "1", "7–7.5", "4 分钟", "100", "3", "8"]
        report = "\n".join(execution([("周一", "上午", row)]))
        self.assertIn("单次改多次 1 组", report)
        self.assertIn("计划单次，实际 3 次", report)

    def test_correction_scoped_and_idempotent(self):
        from training_trends import corrected_work_sets
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "report").mkdir()
            change = dict(date="2026-12-29", localid="1", source="review", changes=[
                {"from":"A", "to":"B", "sets":[[89,8]]},
                {"from":"B", "to":"A", "sets":[[68,10]]}])
            (root / "report/movement-corrections.json").write_text(json.dumps([change]))
            rows = [dict(datestr=change["date"], localid=i, movement=n, kind="strength",
                         set_type="", weight_kg=w, reps=r)
                    for i,n,w,r in [(1,"A",89,8),(1,"B",68,10),(2,"A",89,8)]]
            valid = corrected_work_sets(root, rows)
            self.assertEqual([x["movement"] for x in valid], ["B","A","A"])
            self.assertEqual(rows[0]["movement"], "A")
            self.assertEqual(corrected_work_sets(root, valid), valid)
            rows[0]["weight_kg"] = 88
            with self.assertRaises(ValueError):
                corrected_work_sets(root, rows)

    def test_truncation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / 'data/2026/12/23.json'
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({'res': {'trains': [], 'truncated': True}}))
            with self.assertRaises(ValueError):
                cached(root)


class PerformanceTests(unittest.TestCase):
    def setUp(self):
        from exercise_catalog import Catalog
        self.catalog = Catalog()

    @staticmethod
    def row(name, date='2026-12-21', weight=80, rpe='7'):
        return dict(datestr=date, movement=name, localid=date, weight_kg=weight,
                    reps='5.', rpe=rpe, kind='strength', set_type='')

    def test_history_only_alias(self):
        from exercise_catalog import classify
        for name in ('杠铃单腿硬拉', '单腿哑铃硬拉', '单腿 RDL', '单腿罗马尼亚硬拉'):
            self.assertEqual(self.catalog.group(name), '单腿髋铰链')
            self.assertEqual(classify(name, self.catalog.table), '单腿髋铰链')
        self.assertEqual(self.catalog.group('三点支撑单臂哑铃划船'), '自由划船')
        self.assertEqual(self.catalog.group('单臂绳索划船'), '绳索划船')
        self.assertIsNone(classify('宽距下拉', self.catalog.table))
        self.assertEqual(self.catalog.group('宽距下拉'), '高位下拉')
        self.assertEqual(self.catalog.group('上斜哑铃卧推'), '上斜')
        self.assertIsNone(self.catalog.group('髋外展拉伸'))

    def test_volume_across_sunday(self):
        from performance import volume
        rows = [self.row('杠铃卧推', '2026-12-20'), self.row('双杠臂屈伸（辅助）', rpe='')]
        text = volume({dt.date.fromisoformat(r['datestr']) for r in rows}, rows, self.catalog)
        latest = text.split('## ')[1]
        for term in ('主计 1 组', '| 胸 | 1 | 0 |', '| 三头 | 0 | 1 |',
                     '12-20 → 12-21', '0 / 0 / 0 / 1 组'):
            self.assertIn(term, latest)

    def test_separate_assistance_and_raw_names(self):
        from performance import strength
        text = strength([self.row('引体向上', weight=94), self.row('双杠臂屈伸（辅助）'),
                         self.row('引体向上（辅助）')], self.catalog)
        self.assertEqual(text.count('## '), 3)
        self.assertNotIn('最重记录', text)
        self.assertIn('94×5 @7', text)

    def test_progress_and_missing_effort(self):
        from performance import strength
        rows = [self.row('杠铃卧推'), self.row('杠铃卧推', '2026-12-22', 85)]
        text = strength(rows, self.catalog)
        self.assertIn('80 → 85 kg', text)
        self.assertIn('99.2', text)
        rows[0]['rpe'] = ''
        self.assertNotIn('80 → 85 kg', strength(rows, self.catalog))

    def test_inventory_preserves_warmups(self):
        from performance import inventory
        from training_trends import work_sets
        row = self.row('杠铃卧推')
        rows = [row, dict(row, set_type='热'), dict(row, kind='cardio', movement='步行')]
        self.assertEqual(work_sets(rows), [row])
        self.assertIn('共 3 条', inventory(rows, self.catalog))
