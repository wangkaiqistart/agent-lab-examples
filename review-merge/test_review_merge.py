import unittest
from dataclasses import replace
from itertools import permutations

from review_merge import Observation, merge, sample


class MergeTests(unittest.TestCase):
    def setUp(self):
        self.rows, self.events, self.revision, self.files = sample()

    def report(self):
        return merge(self.rows, self.events, self.revision, self.files)

    def test_independent_reasons(self):
        result = self.report()
        self.assertEqual(result["status"], "hold")
        self.assertEqual(result["rejected"], {"lines": "no_evidence"})
        self.assertEqual(result["blocked"], {"perf": "timeout"})
        self.assertEqual(
            result["conflicts"], {"用户隔离": {"未覆盖": ["owner"], "已覆盖": ["second"]}}
        )
        self.assertEqual(result["uncontested"], {})

    def test_arrival_order_does_not_choose_winner(self):
        """先返回的审查报告能决定最终结论吗？

        对同一组报告枚举所有到达次序，保持事件、版本和文件不变。
        每次都对比完整汇总，避免排序变化改变冲突判定。
        """
        expected = self.report()
        for order in permutations(self.rows):
            self.assertEqual(merge(order, self.events, self.revision, self.files), expected)

    def test_complete_still_needs_review(self):
        self.rows[1] = replace(self.rows[1], claim="未覆盖")
        self.rows[2] = replace(self.rows[2], claim="未覆盖", quote="assert orders")
        self.rows.append(
            Observation("perf", "r7", "查询次数", "待实测", "orders.py", "return all_orders")
        )
        self.events["perf"] = "finished"
        result = self.report()
        self.assertEqual(result["status"], "ready_for_review")
        self.assertEqual(result["uncontested"]["用户隔离"]["未覆盖"], ["owner", "second"])
        self.assertEqual(len(result["uncontested"]), 3)

    def test_wording_is_literal(self):
        self.rows[0] = replace(self.rows[0], claim="有测试")
        claims = self.report()["conflicts"]["用户隔离"]
        self.assertEqual(claims, {"有测试": ["owner"], "已覆盖": ["second"]})

    def test_missing_text_cannot_approve(self):
        for field in ("claim", "quote"):
            self.rows[0] = replace(sample()[0][0], **{field: None})
            self.assertEqual(self.report()["rejected"]["owner"], "missing_text")

    def test_no_end_event(self):
        del self.events["owner"]
        self.assertEqual(self.report()["blocked"]["owner"], "no_event")

    def test_missing_report(self):
        self.events["perf"] = "finished"
        self.assertEqual(self.report()["blocked"]["perf"], "missing_report")

    def test_execution_failure_beats_text(self):
        self.events["second"] = "error"
        self.assertEqual(self.report()["blocked"]["second"], "error")
        self.assertEqual(self.report()["conflicts"], {})

    def test_reject_unknown_or_duplicate_job(self):
        for task in ("unexpected", "owner"):
            with self.assertRaises(ValueError):
                merge(
                    self.rows + [replace(self.rows[0], task=task)],
                    self.events,
                    self.revision,
                    self.files,
                )

    def test_version_and_assignment(self):
        self.rows[0] = replace(self.rows[0], revision="r6")
        self.rows[1] = replace(self.rows[1], issue="明细完整")
        self.assertEqual(self.report()["rejected"]["owner"], "wrong_scope")
        self.assertEqual(self.report()["rejected"]["second"], "wrong_scope")

    def test_quote_and_source(self):
        self.rows[0] = replace(self.rows[0], quote=" ")
        self.rows[1] = replace(self.rows[1], source="other.py")
        self.assertEqual(self.report()["rejected"]["owner"], "missing_text")
        self.assertEqual(self.report()["rejected"]["second"], "no_evidence")


class Example(unittest.TestCase):
    def test_report_matches_example(self):
        import json
        from dataclasses import asdict
        from pathlib import Path

        from review_merge import sample

        self.assertEqual(
            asdict(sample()[0][0]),
            json.loads(Path(__file__).with_name("report.json").read_text()),
        )


if __name__ == "__main__":
    unittest.main()
