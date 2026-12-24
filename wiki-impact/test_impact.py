import unittest

from impact import PAGES, affected, fingerprint, validate
from session import refresh_expiry


class Impact(unittest.TestCase):
    def test_cycle(self):
        pages = dict(PAGES, 问答={"导读", "登录规则"})
        direct, indirect = affected(["登录规则"], pages)
        self.assertEqual(set(direct), {"会话", "问答", "类型对照"})
        self.assertEqual(set(indirect), {"技术页", "导读"})

    def test_unrelated(self):
        self.assertEqual(affected(["发票"], PAGES), [])

    def test_drift(self):
        old = {"a": fingerprint(b"old"), "b": fingerprint(b""), "c": fingerprint(b"ok")}
        self.assertEqual(validate(old, {"a": b"new", "c": b"ok"}), ["a", "b"])

    def test_minutes_vs_seconds(self):
        self.assertEqual(refresh_expiry(100), 1900)
        self.assertNotEqual(refresh_expiry(100), 3700)
