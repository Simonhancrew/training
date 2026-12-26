"""Offline checks with synthetic input, no network or personal data required."""
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

import knowledge as kb


def entry(**fields):
    return dict(id="PMID-123", title="Sample", design="article",
                topics=["test"], status="metadata",
                url="https://pubmed.ncbi.nlm.nih.gov/123/", doi="10.1000/test") | fields


class KnowledgeTests(unittest.TestCase):
    def test_aliases_and_duplicate_identifiers(self):
        _, urls = kb.registry([entry()])
        self.assertEqual(urls[kb.normalize("https://doi.org/10.1000/TEST/")], "PMID-123")
        for other in [entry(), entry(id="PMID-124", url="https://doi.org/10.1000/TEST")]:
            with self.assertRaises(ValueError):
                kb.registry([entry(), other])

    def test_no_unsubstantiated_review(self):
        with self.assertRaises(ValueError):
            kb.registry([entry(status="reviewed")])

    def test_share_is_opt_in(self):
        name = "knowledge/principles.md"
        kb.check_share(name, "[研究](https://pubmed.ncbi.nlm.nih.gov/123/)")
        for text in ["[档案](../personal/test.md)", "C:/Users/example", "本人训练目标", "Bearer DEMO"]:
            with self.assertRaises(ValueError):
                kb.check_share(name, text)
        with self.assertRaises(ValueError):
            kb.check_share("personal/test.md", "test")

    def test_link_and_anchor(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(kb, "ROOT", Path(tmp)):
            f = Path(tmp) / "guide.md"
            f.write_text("# 示例\n## 一、查资料\n", encoding="utf8")
            kb.check_links(f, "[ok](#一查资料)")
            for text in ["[bad](#missing)", "[bad](other.md)"]:
                with self.assertRaises(ValueError):
                    kb.check_links(f, text)

    def test_missing_document_or_citation(self):
        with tempfile.TemporaryDirectory() as tmp:
            docs = Path(tmp)
            shelf = docs / "studies.json"
            home = docs / "README.md"
            page = docs / "sample.md"
            page.write_text("# Sample\n[ref](https://doi.org/10.1000/test)", encoding="utf8")
            home.write_text("# Home", encoding="utf8")
            with patch.multiple(kb, DOCS=docs, REGISTRY=shelf, PUBLIC=set()):
                shelf.write_text("[]")
                with self.assertRaisesRegex(ValueError, "首页未收录"):
                    kb.build()
                home.write_text("# Home\n[Sample](sample.md)", encoding="utf8")
                with self.assertRaisesRegex(ValueError, "未登记"):
                    kb.build()
                shelf.write_text(json.dumps([entry(status="retracted")]))
                with self.assertRaisesRegex(ValueError, "停用"):
                    kb.build()
                shelf.write_text(json.dumps([entry()]))
                _, index = kb.build()
                self.assertEqual(index["citations"]["PMID-123"][0]["line"], 2)

    def test_registry_and_index_current(self):
        items, data = kb.build()
        self.assertEqual(data, json.loads(kb.read(kb.INDEX)))
        self.assertEqual(kb.catalog(items, data), kb.read(kb.CATALOG))
        self.assertEqual(items["PMID-33337690"]["status"], "retracted")
        self.assertNotIn("PMID-33337690", data["citations"])
