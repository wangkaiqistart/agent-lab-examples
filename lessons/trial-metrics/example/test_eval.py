import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier

from grader import check, decide
from inventory import Inventory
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

    def test_numbers_are_not_flags(self):
        # Python 中 False == 0。只比较字典，下面两条记录都会被误收。
        row = run_trial("concurrent", "v2")
        self.assertEqual(row["after"]["stock"], 0)
        row["after"]["stock"] = False
        self.assertEqual(check(row)[0], "pending")
        row = run_trial("contract", "v2")
        row["actions"][0]["request"]["qty"] = False
        self.assertEqual(check(row)[0], "pending")
        row = run_trial("normal", "v2")
        row["after"]["records"][0][2] = 2.0
        self.assertEqual(check(row)[0], "pending")

    def test_bad_metadata_cannot_confirm_delivery(self):
        row = run_trial("normal", "v2")
        for change in (
            {"run_id": " "},
            {"checked_version": True, "delivered_version": True},
            {"rules_before": 1, "rules_after": 1},
            {"before": {"stock": 10.0, "records": []}},
        ):
            with self.subTest(change=change):
                bad = row | change
                self.assertEqual(decide(bad, review_for(bad))[0], "pending")
        self.assertEqual(decide(row, "通过")[0], "pending")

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

    def test_concurrent_retries_share_one_reservation(self):
        # 与 concurrent 题区分开。六个执行者用的都是同一张订单。
        with TemporaryDirectory() as root:
            inventory = Inventory(Path(root) / "stock.db", "v2")
            ready = Barrier(6, timeout=10)

            def retry(_):
                ready.wait()
                return inventory.reserve("A", "pen", 2)

            with ThreadPoolExecutor(max_workers=6) as pool:
                responses = list(pool.map(retry, range(6)))
            self.assertEqual(responses, [{"status": "ok", "request_id": "A"}] * 6)
            self.assertEqual(inventory.snapshot(), {"stock": 8, "records": [["A", "pen", 2]]})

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
