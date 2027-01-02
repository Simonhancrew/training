"""Offline tests for weekly rules. All modified copies live in a temporary folder."""
import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import validate_training_plan as validator
import xunji_templates as templates
from week_checklist import DAYS

MONDAY = dt.date(2026, 12, 21)


def sample():
    lines, sections = [], []
    for i, day in enumerate(DAYS):
        date = (MONDAY + dt.timedelta(days=i)).strftime("%m-%d")
        count = 3 if i in (0, 3, 5) else 0
        lines.append(f"| {date} | test | {count} | 0 |")
        sections.extend([f"## 周{day} {date}｜训练", "### 午间",
                         "| 完成 | 动作 | 类型 | 组次 | 计划 kg | 次数或时长 | 目标 RPE | 休息 | 实做 kg | 实做次数或时长 | 实际 RPE |"])
        if count:
            name = "俯卧撑" if i == 5 else "平板卧推"
            for j in range(1, 4):
                sections.append(f"| [ ] | {name} | 工作 | {j}/3 | 自重 | 10 | 8 | 90 秒 |  |  |  |")
        else:
            sections.append("| [ ] | 轻走 | 恢复 | 1/1 | — | 10 分钟 | 轻松 | 按需 |  |  |  |")
    return "\n".join(lines + sections + ["## 训练量核对", "抗阻上限 9 组。控制合计 0 组。", "部位上限 胸=9"])


class PlanTests(unittest.TestCase):
    def compact_sample(self):
        from plan_layout import table
        lines = ['| 日期 | 主题 | 抗阻组（含选做） | 控制组 |', '|---|---|---|---|']
        rows = []
        for line in sample().splitlines():
            if line.startswith('| [ ]'):
                rows.append([value.strip() for value in line.strip('|').split('|')])
                continue
            if rows:
                lines.extend(table(rows))
                rows = []
            if not line.startswith('| 完成'):
                lines.append(line)
        return '\n'.join(lines)

    def test_compact_layout(self):
        text = self.compact_sample()
        errors, _, pending, _, _ = self.check(text)
        self.assertFalse(errors)
        self.assertIn('恢复分段', pending)
        for old, new in [('| 12-21', '\n| 12-21'), ('### 午间', '### 午间\n### 午间'),
                         ('## 训练量核对', '## 周内调整与反馈\n## 训练量核对'),
                         ('| 日期', '胸 8 组。\n| 日期')]:
            with self.subTest(new=new):
                self.assertTrue(self.check(text.replace(old, new, 1))[0])
        wrist = text.replace('轻走', '腕伸等长').replace('恢复 1/1', '准备 1/1')
        self.assertIn('腕部准备', self.check(wrist)[2])

    def test_static_targets(self):
        from week_checklist import static_page, parse
        self.check(self.compact_sample())
        page = static_page(parse(self.path, review=''))
        self.assertEqual(page.count('<th rowspan="3">平板卧推</th>'), 2)
        self.assertEqual(page.count('<td>工作 '), 9)
        self.assertNotIn('实做', page)

    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.path = self.root / "2026-12-21_week02.md"

    def check(self, text, **kwargs):
        self.path.write_text(text, encoding="utf8")
        kwargs.setdefault("today", MONDAY)
        return validator.check(self.path, **kwargs)

    def test_heavy_single_uses_distinct_rpe_limit(self):
        text = sample().replace("平板卧推 | 工作 | 1/3 | 自重 | 10 | 8 |",
                                "平板卧推 | 顶组 | 1/1 | 95 | 1 | 7 |", 1)
        text = text.replace("工作 | 2/3", "回退 | 1/2", 1).replace("工作 | 3/3", "回退 | 2/2", 1)
        key = "单次-2026-12-21-平板卧推"
        for rpe in ("7", "7–7.5", "≤8", "8", "8.5", "9"):
            case = text.replace("95 | 1 | 7", "95 | 1 | " + rpe)
            errors, warnings, pending, _, _ = self.check(case)
            self.assertFalse(errors)
            self.assertEqual(key in pending, rpe in ("8.5", "9"))
            self.assertNotIn("强度-平板卧推", warnings)
        self.assertNotIn(key, self.check(case + "\n- 例外 " + key + "｜峰值验收，当日复核")[2])

    def test_multiple_bench_singles_need_review(self):
        text = sample().replace("平板卧推 | 工作 | 1/3 | 自重 | 10 |",
                                "平板卧推 | 工作 | 1/3 | 95 | 1 |")
        self.assertIn("卧推单次", self.check(text)[2])
        self.assertNotIn("卧推单次", self.check(text + "\n- 例外 卧推单次｜阶段验收，有异常立即停")[2])

    def test_copenhagen_shares_adduction_volume_without_double_counting(self):
        text = sample().replace("俯卧撑 | 工作 | 1/3", "坐姿髋内收 | 工作 | 1/1")
        text = text.replace("俯卧撑 | 工作 | 2/3 | 自重 | 10", "短杠杆哥本哈根支撑 | 工作 | 1/1 | 自重 | 10 秒/侧")
        text = text.replace("俯卧撑 | 工作 | 3/3", "俯卧撑 | 工作 | 1/1").replace("胸=9", "胸=7 髋内收=2")
        errors, _, pending, counts, _ = self.check(text)
        self.assertFalse(errors)
        self.assertNotIn("内收", pending)
        self.assertEqual(counts, {"胸": 7, "髋内收": 2})
        optional = text.replace("哥本哈根支撑 | 工作", "哥本哈根支撑 | 选做")
        self.assertIn("内收", self.check(optional)[2])

    def test_single_leg_hinge_is_accessory_only(self):
        text = sample().replace("俯卧撑 | 工作 | 1/3", "双腿 RDL | 工作 | 1/2")
        text = text.replace("俯卧撑 | 工作 | 2/3", "双腿 RDL | 工作 | 2/2")
        text = text.replace("俯卧撑 | 工作 | 3/3", "单腿哑铃硬拉 | 工作 | 1/1")
        text = text.replace("胸=9", "胸=6 腘绳肌=3")
        errors, warnings, _, counts, _ = self.check(text)
        self.assertFalse(errors)
        self.assertEqual(counts["腘绳肌"], 3)
        self.assertNotIn("主拉频率", warnings)
        self.assertNotIn("主要髋铰链", warnings)
        self.assertIn("主要髋铰链", self.check(text.replace("双腿 RDL", "杠铃单腿硬拉"))[1])

    def test_summary(self):
        errors, _, pending, counts, done = self.check(sample())
        self.assertEqual(errors, [])
        self.assertEqual(counts, {"胸": 9})
        self.assertFalse(done)
        self.assertNotIn("平板", pending)
        self.assertIn("恢复-肩袖", pending)

    def test_substitution(self):
        text = sample().replace("俯卧撑", "哑铃弯举")
        errors, _, pending, _, _ = self.check(text)
        self.assertTrue(errors)
        self.assertIn("俯卧撑", pending)
        self.assertIn("哑铃弯举", pending)
        self.assertNotIn("俯卧撑", self.check(text + "\n- 例外 俯卧撑｜腕部反应，周日复查")[2])

    def test_duplicate_or_draft(self):
        self.check(sample())
        draft = self.root / "2026-12-21_week02_draft.md"
        draft.write_text(sample(), encoding="utf8")
        for path in (self.path, draft):
            with self.assertRaises(ValueError):
                validator.check(path)

    def test_bad_values(self):
        for change in [("上限 9", "上限 199"), ("胸=9", "胸=10"),
                       ("| 8 |", "| 17 |"), ("| 8 |", "| 9–7 |"),
                       ("|  |  |  |", "|  |  | 11 |")]:
            with self.subTest(change=change):
                self.assertTrue(self.check(sample().replace(*change))[0])

    def test_missing_row_and_bad_daily_count(self):
        for text in (sample().replace("1/3", "2/3", 1), sample().replace("test | 3", "test | 4", 1)):
            with self.assertRaises(ValueError):
                self.check(text)

    def test_protected_sets(self):
        original = self.root / "2026-12-21_week02.md"
        prior = self.root / "backup" / original.name
        prior.parent.mkdir()
        for mark in ("[x]", "[-]"):
            prior.write_text(sample().replace("[ ]", mark, 1), encoding="utf8")
            self.path = self.root / "work" / original.name
            self.path.parent.mkdir(exist_ok=True)
            self.assertTrue(self.check(sample(), baseline=prior)[0])

    def test_day_guard_and_conflict(self):
        self.assertIn("提前排课", self.check(sample(), today=MONDAY-dt.timedelta(days=2))[2])
        self.assertIn("周日收尾", self.check(sample(), today=MONDAY-dt.timedelta(days=1))[2])
        mixed = sample().replace("平板卧推 | 工作 | 1/3", "后蹲 | 工作 | 1/1", 1)
        mixed = mixed.replace("2/3 | 自重", "1/2 | 自重", 1).replace("3/3 | 自重", "2/2 | 自重", 1)
        self.assertIn("蹲推分日", self.check(mixed)[2])
        self.assertIn("平板", self.check(mixed)[2])

    def test_effort_and_sunday_confirmation(self):
        text = sample().replace("| 8 |", "| 6 |")
        self.assertIn("强度-平板卧推", self.check(text)[2])
        reviewed = sample() + "\n上周日收尾已确认"
        self.assertNotIn("周日收尾", self.check(reviewed, today=MONDAY-dt.timedelta(days=1))[2])

    def test_ytwl_before_chest(self):
        key = "YTWL-2026-12-21-日间"
        rows = "".join(f"| [ ] | YTWL {letter} | 准备 | 1/1 | 徒手 | 5 | ≤4 | 10 秒 |  |  |  |\n"
                       for letter in "YTWL")
        text = sample().replace("| [ ] | 平板卧推", rows + "| [ ] | 平板卧推", 1)
        self.assertNotIn(key, self.check(text)[2])
        self.assertIn(key, self.check(text.replace("YTWL W", "墙滑"))[2])
        self.assertIn(key.replace("21", "24"), self.check(text)[2])

    def test_spine_warmup_each_session(self):
        row = "| [ ] | 侧卧开书 | 准备 | 1/1 | 自重 | 5次/侧 | 轻松 | 按需 |  |  |  |\n"
        key = "脊柱-2026-12-21-日间"
        self.assertIn(key, self.check(sample())[2])
        first = sample().replace("| [ ] | 平板卧推", row + "| [ ] | 平板卧推", 1)
        self.assertNotIn(key, self.check(first)[2])
        self.assertIn(key.replace("21", "24"), self.check(first)[2])
        late = sample().replace("## 周二", row + "## 周二")
        self.assertIn(key, self.check(late)[2])

    def test_grouped_plan_and_review(self):
        from plan_layout import expand, table, LEGACY
        rows = [['[ ]', '卧推', '工作', f'{i}/2', '70', '8', '7', '2 分钟'] for i in (1, 2)]
        html = table(rows)
        self.assertEqual(sum('卧推' in line for line in html), 1)
        plan = ['## 周一 12-21｜推', '### 午间'] + html
        log = '## 逐组记录\n### 2026-12-21｜午间\n' + (
            '| [x] | 卧推 | 工作 | 1/3 | 75 | 8 | 7 |\n'
            '| [-] | 卧推 | 工作 | 2/3 |  |  |  |\n'
            '| [x] | 卧推 | 加练工作 | 3/3 | 60 | 5 | 6 |')
        joined = expand(plan, log, MONDAY)
        self.assertIn(LEGACY, joined)
        self.assertIn('75 | 8 | 7', joined[-3])
        self.assertIn('[-]', joined[-2])
        self.assertIn('计划外', joined[-1])
        with self.assertRaises(ValueError):
            expand(plan, log.replace('卧推', '深蹲'), MONDAY)
        with self.assertRaises(ValueError):
            expand([line.replace('rowspan="2"', 'rowspan="3"') for line in plan], log, MONDAY)

    def test_documented_formats_match_parser(self):
        from plan_layout import LOG, TITLE, records
        root = Path(__file__).resolve().parents[1]
        plan = (root / "plan/templates/week.md").read_text(encoding="utf8")
        review = (root / "report/templates/week-review.md").read_text(encoding="utf8")
        self.assertEqual(plan.count(TITLE), 7)
        self.assertEqual(review.splitlines().count(LOG), 1)
        example = review.replace("YYYY-MM-DD｜午间主课", "2026-12-21｜午间主课")
        self.assertEqual(len(records(example)[0]), 1)

    def test_review_log_conflicts(self):
        from plan_layout import records
        log = "## 逐组记录\n### 2026-12-21｜午间\n"
        with self.assertRaisesRegex(ValueError, "多个逐组记录"):
            records(log + log)
        with self.assertRaisesRegex(ValueError, "无实做数据"):
            records(log + "| [ ] | 卧推 | 工作 | 1/2 | | | |")
        self.assertEqual(records("正文提到 `## 逐组记录`")[0], {})

    def test_extra_set_preserves_original_identity(self):
        def logged(fraction, weight):
            row = ["[x]", "卧推", "工作", fraction, "70", "8", "7", "90 秒", weight, "8", "7"]
            return validator.protected({"days": [{"date": "2026-12-21", "rows": [(1, "午间", row)]}]})

        self.assertEqual(logged("1/2", "70"), logged("1/3", "70"))
        self.assertNotEqual(logged("1/2", "70"), logged("2/3", "70"))
        self.assertNotEqual(logged("1/2", "70"), logged("1/3", "75"))

    def test_capacity(self):
        limits = dict(folders_per_user=1, templates_per_folder=15,
                      movements_per_template=15, sets_per_movement=20)
        snap = dict(folder={"name":"Agent"}, folder_id=1, template_versions={}, templates=[], limits=limits)
        (self.root / "catalog.json").write_text(json.dumps({"res":{"movements":[{"name":"row"}]}}))
        with patch.object(templates, "OUT", self.root):
            for n, m, s in [(16, 1, 1), (1, 16, 1), (1, 1, 21), (1, 15, 20)]:
                moves = [dict(name="row", sets=[{"reps": 5}] * s)] * m
                items = [dict(client_id=str(i), name="A", movements=moves) for i in range(n)]
                payload = dict(confirmed=True, mutation_id="offline", upserts=items)
                if (n, m, s) == (1, 15, 20):
                    validator.validate_templates(payload, snap)
                else:
                    with self.assertRaises(ValueError):
                        validator.validate_templates(payload, snap)
