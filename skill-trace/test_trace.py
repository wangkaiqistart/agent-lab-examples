import unittest

from inspect_skill import evaluate, sample


class TraceChecks(unittest.TestCase):
    def test_failed_or_wrong_read(self):
        """记录里出现过读取操作，能把技能状态升级为已读取吗？

        分别替换路径、把读取标为失败、返回过期内容。
        三组结果都停在 selected，避免把任意文件访问误认作目标技能的成功读取。
        """
        for mismatch in [dict(path="other/SKILL.md"), dict(ok=False), dict(body="old")]:
            records = sample()
            records[1].update(mismatch)
            self.assertEqual(evaluate("review", records), "selected")

    def test_explicit(self):
        records = sample()
        records[1]["action"] = "expand"
        self.assertEqual(evaluate("review", records), "reported")

    def test_mixed_tasks(self):
        records = sample()
        records[2]["task"] = "other"
        self.assertEqual(evaluate("review", records), "loaded")

    def test_incomplete(self):
        records = sample()
        records[-1]["items"].pop()
        self.assertEqual(evaluate("review", records), "executed")

    def test_coverage_not_multiplicity(self):
        events = sample()
        events[2]["observations"].append("owner")
        self.assertEqual(evaluate("review", events), "reported")
        events[2]["observations"].remove("queries")
        self.assertEqual(evaluate("review", events), "loaded")

    def test_missing_field_or_early_report(self):
        events = sample()
        self.assertEqual(evaluate("review", events[:2] + events[2:][::-1]), "executed")
        for i, field, expected in [
            (0, "name", "missing"),
            (1, "action", "selected"),
            (2, "observations", "loaded"),
            (3, "items", "executed"),
        ]:
            records = sample()
            del records[i][field]
            self.assertEqual(evaluate("review", records), expected)
