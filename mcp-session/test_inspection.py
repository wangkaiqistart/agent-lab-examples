import unittest

from inspection import Report


class ThreeChannels(unittest.TestCase):
    def test_never_infer_delivery_from_view(self):
        report = Report("U3", "C2", "T9")
        report.receive("tool", "C2", {"devices": ["A", "B"]})
        self.assertEqual(report.receive("ui", "U3", {"event": "RunFinished"}), "waiting")
        self.assertTrue(report.ui_closed)
        with self.assertRaises(ValueError):
            report.receive("task", "U3", {})
        for result in ([], ["A"], ["A", "B", "A"]):
            self.assertEqual(
                report.receive("task", "T9", {"state": "completed", "checked": result}),
                "needs_review",
            )
        self.assertEqual(
            report.receive("task", "T9", {"state": "completed", "checked": ["B", "A"]}),
            "accepted",
        )

    def test_both_lists_must_be_explicit(self):
        report = Report("U3", "C2", "T9")
        valid = ["A", "B"]
        for bad in ("AB", {"A": False, "B": False}, None, ["A", "B", "A"], [" "], [[]]):
            with self.subTest(invalid=bad):
                report.receive("tool", "C2", {"devices": valid})
                status = report.receive("task", "T9", {"state": "completed", "checked": bad})
                self.assertEqual(status, "needs_review")
                report.receive("tool", "C2", {"devices": bad})
                status = report.receive("task", "T9", {"state": "completed", "checked": valid})
                self.assertEqual(status, "needs_review")

    def test_new_scope_needs_new_acceptance(self):
        report = Report("U3", "C2", "T9")
        report.receive("tool", "C2", {"devices": ["A", "B"]})
        receipt = {"state": "completed", "checked": ["B", "A"]}
        self.assertEqual(report.receive("task", "T9", receipt), "accepted")
        self.assertEqual(report.receive("tool", "C2", {"devices": ["B", "A"]}), "accepted")
        self.assertEqual(
            report.receive("tool", "C2", {"devices": ["A", "B", "C"]}), "needs_review"
        )
        self.assertEqual(report.receive("task", "T9", receipt), "needs_review")
        receipt["checked"].append("C")
        self.assertEqual(report.receive("task", "T9", receipt), "accepted")
        self.assertEqual(report.receive("tool", "C2", None), "needs_review")
        self.assertEqual(report.receive("task", "T9", receipt), "needs_review")
