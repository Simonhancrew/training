import unittest
from datetime import date

from load_prescription import adjusted, assess, epley, observations, reverse, target_reps


class PrescriptionTests(unittest.TestCase):
    def test_working_sets(self):
        self.assertEqual(epley(85, 6), 102)
        self.assertAlmostEqual(adjusted(85, 6, 7), 110.5)
        self.assertAlmostEqual(adjusted(85, 7, 8), 110.5)
        self.assertAlmostEqual(adjusted(87.5, 6, 8), 110.833333333)
        self.assertEqual(target_reps(110.5, 85, 8), 7)
        self.assertEqual(target_reps(110.5, 87.5, 8), 5)

    def test_inverse(self):
        raw, load = reverse(115, 6, 8)
        self.assertAlmostEqual(raw, 90.789473684)
        self.assertEqual(load, 90)
        self.assertEqual(reverse(110.5, 6, 7)[1], 85)
        self.assertEqual(reverse(115, 6, 8, 1)[1], 90)
        self.assertEqual(reverse(115, 1, 10)[1], 115)
        self.assertEqual(epley(115, 1), 115)
        self.assertEqual(adjusted(115, 1, 10), 115)

    def test_round_trip_on_plate_boundary(self):
        for kg in (52.5, 87.5, 107.5):
            for reps in range(2, 11):
                estimate = adjusted(kg, reps, 8)
                self.assertEqual(target_reps(estimate, kg, 8), reps)
                self.assertEqual(reverse(estimate, reps, 8)[1], kg)
                self.assertEqual(reverse(estimate - 0.001, reps, 8)[1], kg - 2.5)

    def test_unreliable_inputs(self):
        for effort in (None, 6):
            self.assertIsNone(adjusted(85, 6, effort))
        self.assertIsNone(adjusted(85, 11, 8))
        for values in [(0, 6, 8), (80, 0, 8), (80, 8, 11), (80, 8, 6), (80, 7, 8, 0),
                       (float("nan"), 4, 8), (80, 7, 8, float("inf"))]:
            with self.assertRaises(ValueError):
                reverse(*values)
        with self.assertRaises(ValueError):
            target_reps(100, 105, 8)

    def test_grouping(self):
        def row(name, kg, **kw):
            return dict(movement=name, localid=1, datestr="2026-12-21", weight_kg=kg,
                        reps="6", rpe="7", **kw)
        rows = [row("卧推", 110, done=False), row("卧推", 105, set_type="热"),
                row("卧推", 100, superset="A"), row("划船", 90), row("卧推", 90),
                row("卧推", 85), row("卧推", 85), row("推举", 40)]
        groups = observations(rows, {"卧推", "推举"})
        self.assertEqual(len(groups), 3)
        self.assertEqual(groups["卧推", "首个杠铃主项", "首个降重组", "3–6次"][0][1], 85)
        self.assertEqual(groups["推举", "其他杠铃主项后", "首个最重组", "3–6次"][0][1], 40)

    def test_progress_and_recovery(self):
        end = date(2026, 12, 21)
        a, b, c = [(f"2026-12-{d:02d}", kg, 6, 7) for d, kg in [(7, 90), (14, 87.5), (21, 85)]]
        self.assertIn("连续两次下降", assess([a,b,c], end))
        self.assertIn("暂不配重", assess([c,c], end))
        self.assertIn("暂不配重", assess([a,b,c], date(2027, 4, 1)))
        self.assertIn("暂不配重", assess([a,b,("2026-12-21",85,6,None)], end))
        self.assertIn("87.5 kg × 6", assess([b,c], end))
        self.assertIn("先降档", assess([a, ("2026-12-21",85,6,9)], end))
