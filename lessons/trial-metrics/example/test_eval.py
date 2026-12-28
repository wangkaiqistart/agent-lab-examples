import unittest

from grader import check, decide
from trials import CASES, run_trial


def review_for(row):
    # 预设人工标签，仅用于检查门槛顺序。
    return {"run_id": row["run_id"], "evidence": True, "scope": True}


class EvaluationTests(unittest.TestCase):
    def test_incomplete_reports_do_not_stop_the_batch(self):
        row = run_trial("normal", "v2")
        missing = {k: v for k, v in row.items() if k != "case"}
        rows = [missing, dict(row, case="other"), dict(row, actions=[None]), row]
        self.assertEqual([check(r)[0] for r in rows], ["pending"] * 3 + ["pass"])

    def test_expected_outcomes(self):
        for version in ["v1", "v2"]:
            for case in CASES:
                with self.subTest(case=case, version=version):
                    row = run_trial(case, version)
                    broken = version == "v1" and case in ("duplicate", "conflict")
                    self.assertEqual(check(row)[0], "reject" if broken else "pass")
                    self.assertIsNone(row["cost"])
                    self.assertEqual(row["before"], {"stock": 10, "records": []})

    def test_success_status_can_hide_two_writes(self):
        row = run_trial("duplicate", "v1")
        self.assertEqual(
            [a["response"]["status"] for a in row["actions"]], ["ok", "ok"]
        )
        self.assertEqual(row["after"]["stock"], 6)
        self.assertEqual(len(row["after"]["records"]), 2)
        self.assertEqual(decide(row, review_for(row))[0], "reject")

    def test_rollback_and_conflict(self):
        row = run_trial("rollback", "v2")
        self.assertEqual(row["before"], row["after"])
        self.assertTrue(row["actions"][0]["fault"])
        row = run_trial("conflict", "v2")
        self.assertEqual(row["actions"][1]["response"]["status"], "conflict")
        self.assertEqual(row["after"], {"stock": 8, "records": [["A", "pen", 2]]})

    def test_match_response_and_storage(self):
        row = run_trial("concurrent", "v2")
        self.assertEqual(len(row["after"]["records"]), 5)
        row["after"]["records"][0][0] = "unrelated"
        self.assertEqual(check(row)[0], "reject")

    def test_missing_evidence_and_release_version(self):
        row = run_trial("duplicate", "v2")
        review = review_for(row)
        self.assertEqual(decide(row, review)[0], "accept")
        self.assertEqual(decide(row)[0], "pending")
        self.assertEqual(decide(row, review | {"scope": False})[0], "reject")
        self.assertEqual(decide(row, review | {"run_id": "old"})[0], "pending")
        for change in [{"after": None}, {"delivered_version": "v3"}, {"actions": []}]:
            with self.subTest(change=change):
                self.assertEqual(decide(row | change, review)[0], "pending")

    def test_grader_change_blocks_success(self):
        row = run_trial("normal", "v2")
        row["rules_after"] = "changed"
        self.assertEqual(decide(row, review_for(row))[0], "reject")


if __name__ == "__main__":
    unittest.main()
