import unittest
from dataclasses import replace
from tempfile import TemporaryDirectory

from notebook import Notebook, compare_ttl


class RecallTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.book = Notebook(self.tmp.name, write=True)

    def test_memory_is_a_pointer(self):
        doc = self.book.search("登录会话有效期", kind="doc", k=1)[0][0]
        self.book.remember(doc)
        report = Notebook(self.tmp.name)
        self.assertEqual(report.recall(), doc)
        report.rows = [replace(r, body="变更") if r == doc else r for r in report.rows]
        self.assertIsNone(report.recall())
        with self.assertRaises(PermissionError):
            report.remember(doc)
        with self.assertRaises(ValueError):
            self.book.remember(replace(doc, body="写入不存在的结论"))

    def test_project_and_version(self):
        self.book.remember(self.book.rows[0])
        for identity in (("other", "new"), ("mall", "old")):
            other = Notebook(self.tmp.name, *identity)
            self.assertIsNone(other.recall())
            self.assertEqual(other.search("登录"), [])

    def test_two_sources(self):
        rows = self.book.search("登录会话有效期", k=2)
        self.assertEqual(compare_ttl(rows), ("conflict", {1: 30, 2: 20}))
        self.assertEqual(compare_ttl(self.book.search("登录", kind="code")), ("found", {1: 20}))
        self.assertEqual(compare_ttl(self.book.search("无关", limit=1)), ("no_evidence", {}))
        for index, (row, rendered) in enumerate(rows, 1):
            self.assertTrue(rendered.startswith(f"[{index}] {row.source}:{row.line} "))

    def test_fallback_and_budget(self):
        self.assertEqual(self.book.search("登入", vector_on=False), [])
        self.assertTrue(self.book.search("登入", vector_on=True))
        self.assertEqual(self.book.search("登录", limit=1), [])
        self.assertEqual(self.book.search("登录", kind="code", vector_on=False), [])
