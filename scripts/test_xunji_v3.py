"""Offline regression tests. No Xunji account needed."""
import gzip
import io
import contextlib
import sys
import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

import fetch_body
import fetch_trains
import xunji_api as api
import xunji_templates as templates


def limited():
    return urllib.error.HTTPError("https://example.invalid", 429, "limit", {},
                                  io.BytesIO(b'{"retry_after_ms":500}'))


class ClientTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(api, "ENV_FILE", self.root / "env"))
        self.enterContext(patch.dict(api.os.environ, {"XUNJI_V3_API_KEY": "dummy-v3"}))
        self.http = self.enterContext(patch.object(api.urllib.request, "urlopen"))
        self.enterContext(patch.object(api, "_throttle"))
        self.sleep = self.enterContext(patch.object(api.time, "sleep"))

    def test_key_priority(self):
        api.ENV_FILE.write_text("XUNJI_V3_API_KEY=local-test", encoding="utf-8-sig")
        self.assertEqual(api._key(), "dummy-v3")
        del api.os.environ["XUNJI_V3_API_KEY"]
        self.assertEqual(api._key(), "local-test")
        api.ENV_FILE.unlink()
        with self.assertRaises(RuntimeError):
            api._key()

    def test_rate_limited_read(self):
        result = {"res": {"trains": []}}
        self.http.return_value.__enter__.return_value.read.return_value = gzip.compress(json.dumps(result).encode())
        self.http.side_effect = [limited(), self.http.return_value]
        self.assertEqual(api.fetch_day("2026-12-22"), result)
        self.sleep.assert_called_once_with(1.0)
        req = self.http.call_args.args[0]
        self.assertTrue(req.full_url.endswith("/open/v3/train/query"))
        self.assertEqual(req.get_header("Authorization"), "Bearer dummy-v3")
        self.assertNotIn(b"dummy-v3", req.data)

    def test_writes_never_retry(self):
        for error in (limited(), TimeoutError()):
            self.http.reset_mock()
            self.http.side_effect = error
            with self.assertRaises(RuntimeError):
                api._post("templates/mutate", {"confirmed": True})
            self.http.assert_called_once()

    def test_request_boundaries(self):
        with self.assertRaises(ValueError):
            api._post("templates/mutate", {})
        with self.assertRaises(ValueError):
            api._post("train/query", {"x": "a" * 262144})
        with self.assertRaises(ValueError):
            api.plan_get("example", "2026-01-01", "2026-12-31")
        self.http.assert_not_called()

    def test_history_compatibility(self):
        day = "2026-12-22"
        record = {"datestr": day, "localid": 7, "movements": []}
        self.enterContext(patch.object(fetch_trains, "RAW_DIR", self.root))
        path = fetch_trains.cache_path(day)
        old = {"res": {"trains": [record]}}
        api.save_json(path, old)
        self.assertEqual(fetch_trains.load_or_fetch(day), old)
        for trains in ([], [dict(record, movements=[{"truncated": True}])]):
            self.enterContext(patch.object(fetch_trains, "fetch_day", return_value={"res": {"trains": trains}}))
            with self.assertRaises(RuntimeError):
                fetch_trains.load_or_fetch(day, force=True)
            self.assertEqual(json.loads(path.read_text()), old)
        fresh = {"res": {"trains": [dict(record, version=2)]}}
        with patch.object(fetch_trains, "fetch_day", return_value=fresh):
            self.assertEqual(fetch_trains.load_or_fetch(day, force=True), fresh)
        self.assertEqual(json.loads(path.read_text()), fresh)

    def test_body_pages(self):
        pages = [{"res": {"records": [1], "truncated": True}}, {"res": {"records": [2]}}]
        with patch.object(fetch_body, "_post", side_effect=pages) as post:
            self.assertEqual(len(fetch_body.fetch_body("2026-12-01", "2026-12-10")["pages"]), 2)
            self.assertEqual(post.call_args.args[1]["offset"], 1)

    def test_custom_template_and_version(self):
        self.enterContext(patch.object(templates, "OUT", self.root))
        api.save_json(self.root / "catalog.json", {"res": {"movements": []}})
        current = dict(folder={"name": "Agent"}, folder_id=1, template_versions={"2": 3},
                       templates=[dict(template_id=2, folder_id=1, movement=[])],
                       custom_movements=[dict(name="Custom", key="custom1")],
                       limits=dict(folders_per_user=1, templates_per_folder=15,
                                   movements_per_template=15, sets_per_movement=20))
        with patch.object(templates, "_post", return_value={"res": current}):
            self.assertEqual(templates.snapshot(), current)
        item = dict(template_id=2, base_version=3, name="example",
                    movements=[dict(name="Custom", key="custom1", sets=[{"reps": 8}])])
        payload = dict(confirmed=True, mutation_id="test", upserts=[item])
        templates.validate(payload, current)
        path = self.root / "reviewed.json"
        api.save_json(path, payload)
        with patch.object(sys, "argv", ["templates", "apply", str(path), "--confirmed"]), \
                patch.object(templates, "_post", side_effect=[
                    {"res": current}, {"res": {"applied": [{"template_id": 2}]}}
                ]) as post, contextlib.redirect_stdout(io.StringIO()):
            templates.main()
            post.assert_called_with("templates/mutate", payload)
            self.assertEqual(post.call_count, 2)
        item["base_version"] = 1
        with self.assertRaises(ValueError):
            templates.validate(payload, current)
