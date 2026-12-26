"""Cache rules for fetch_trains: today is always re-read."""
import datetime as dt
import tempfile
import unittest
from pathlib import Path

from fetch_trains import use_cache

TODAY = dt.date(2026, 12, 24)


class UseCacheTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = Path(self.dir.name) / "24.json"
        self.path.write_text("{}", encoding="utf-8")

    def test_past_day_uses_cache(self):
        self.assertTrue(use_cache(self.path, TODAY - dt.timedelta(days=1), force=False, offline=False, today=TODAY))

    def test_today_ignores_cache(self):
        self.assertFalse(use_cache(self.path, TODAY, force=False, offline=False, today=TODAY))

    def test_force_and_offline(self):
        self.assertFalse(use_cache(self.path, TODAY - dt.timedelta(days=1), force=True, offline=False, today=TODAY))
        self.assertTrue(use_cache(self.path, TODAY, force=False, offline=True, today=TODAY))

    def test_missing_file(self):
        self.assertFalse(use_cache(self.path.with_name("nope.json"), TODAY - dt.timedelta(days=1),
                                   force=False, offline=True, today=TODAY))


if __name__ == "__main__":
    unittest.main()
