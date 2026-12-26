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
