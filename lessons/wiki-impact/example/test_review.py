import unittest
from unittest.mock import patch

from review import PARENTS, can_read, impact, review


class ReviewTests(unittest.TestCase):
    def test_conflict_is_visible(self):
        result = review()
        self.assertTrue(result["changed"])
        self.assertEqual(result["rules"], (30, 60))
        self.assertEqual(result["implementation"], 30)
        self.assertEqual(set(result["recheck"]), {"会话说明", "登录问答"})

    def test_cycle_terminates(self):
        self.assertEqual(impact("a", {"a": {"b"}, "b": {"a"}}), {"b"})

    def test_empty_or_circular_sources_cannot_grant_access(self):
        with patch.dict(PARENTS, {"空页": set(), "摘要": {"空页"}, "甲页": {"乙页"}, "乙页": {"甲页"}}):
            for name in ("空页", "摘要", "甲页", "乙页"):
                with self.subTest(name=name):
                    self.assertFalse(can_read(name, "甲", {name: {"甲"}}))

    def test_revocation_reaches_derived_answer(self):
        access = {key: {"甲", "乙"} for key in ("登录规则", "源码", "测试说明")}
        self.assertTrue(can_read("登录问答", "甲", access))
        access["登录规则"].remove("甲")
        self.assertFalse(can_read("登录问答", "甲", access))
        self.assertTrue(can_read("登录问答", "乙", access))
        self.assertTrue(can_read("接口说明", "甲", access))
        self.assertFalse(can_read("未知来源", "甲", access))
