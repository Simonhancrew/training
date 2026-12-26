import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/training-planner/scripts"))
from planner import build, intake, render


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.profile, self.week = (json.loads((ROOT / "examples" / f"{n}.json").read_text(encoding="utf8"))
                                   for n in ("profile", "week"))
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def test_week(self):
        data = build(self.profile, self.week)
        self.assertEqual(len(data["days"]), 7)
        self.assertEqual(len(data["days"][1]["rows"]), 9)
        self.assertEqual(data["days"][0]["rows"][0][2][2], "恢复")
        output = render(self.profile, self.week, self.folder)
        self.assertEqual(output.read_text(encoding="utf8"), (ROOT/"examples"/output.name).read_text(encoding="utf8"))

    def test_cycle_boundaries(self):
        cycle = self.week["cycle"]
        for start, number, index in [("2025-01-06", 1, 0), ("2025-01-13", 2, 1),
                                     ("2025-01-27", 4, 1)]:
            with self.subTest(start=start):
                week = self.week | {"start": start}
                target = render(self.profile, week, self.folder)
                for path in (target, target.with_suffix(".html")):
                    text = path.read_text(encoding="utf8")
                    self.assertIn(f"周期第 {number}/4 周", text)
                    self.assertIn("当前任务 · " + cycle["phases"][index]["focus"], text)
                    self.assertIn(cycle["phases"][index]["fallback"], text)
        for start in ("2024-12-30", "2025-02-03"):
            with self.assertRaises(ValueError):
                render(self.profile, self.week | {"start": start}, self.folder)
            self.assertFalse((self.folder / (start + ".md")).exists())

    def test_invalid_cycle(self):
        cycle = self.week["cycle"]
        phase = cycle["phases"][0]
        invalid = [{"start": "2025-01-07"}, {"model": ""}, {"reason": None}, {"phases": []}]
        for change in ({"weeks": True}, {"weeks": 0}, {"weeks": 999999999},
                       {"advance": ""}, {"fallback": None}):
            invalid.append({"phases": [phase, phase | change]})
        for change in invalid:
            with self.subTest(change=change), self.assertRaises(ValueError):
                build(self.profile, self.week | {"cycle": cycle | change})

    def test_week_without_cycle(self):
        week = self.week.copy()
        week.pop("cycle")
        result = build(self.profile, week)
        self.assertEqual(result, build(self.profile, week | {"cycle": None}))
        self.assertEqual(result["days"], build(self.profile, self.week)["days"])
        self.assertNotIn("周期第", " ".join(result["lines"]))

    def test_screen(self):
        for state in ({"adult": None}, {"screen":"unknown"}, {"screen":"review"}, {"limits":None},
                      {"slots":[]}, {"goal":None}, {"baseline":None}):
            with self.subTest(state=state), self.assertRaises(ValueError):
                intake(self.profile | state)

    def test_chat_only(self):
        with self.assertRaises(ValueError):
            render(self.profile | {"storage":"chat-only"}, self.week, self.folder)
        self.assertFalse(list(self.folder.iterdir()))

    def test_limits(self):
        with self.assertRaises(ValueError):
            build(self.profile | {"avoid":["坐站"]}, self.week)
        for params in ({"minutes":26}, {"day":3}, {"slot":"其他"}):
            with self.subTest(params=params), self.assertRaises(ValueError):
                build(self.profile, self.week | {"sessions":[self.week["sessions"][0] | params]})

    def test_review_merge(self):
        f = render(self.profile, self.week, self.folder)
        log = f.with_suffix(".review.md")
        note = "## 逐组记录\n### 2025-01-07｜晚间\n| [x] | 椅子坐站 | 工作 | 1/2 | 徒手 | 7 | 6 |"
        log.write_text(note, encoding="utf8")
        render(self.profile, self.week, self.folder)
        self.assertEqual(log.read_text(encoding="utf8"), note)
        self.assertIn('[x]', f.with_suffix('.html').read_text(encoding="utf8"))
        self.assertNotIn('[x]', f.read_text(encoding="utf8"))
        with self.assertRaises(ValueError):
            render(self.profile, self.week | {"focus":"改变"}, self.folder)

    def test_namespaces(self):
        a,b = [render(self.profile,self.week,self.folder/name).with_suffix(".html").read_text(encoding="utf8")
               for name in ["person-a","person-b"]]
        self.assertNotEqual(a,b)
        self.assertNotIn("person-a",a)

    def test_wrong_week(self):
        with self.assertRaises(ValueError):
            build(self.profile, self.week | {"start":"2025-01-07"})
