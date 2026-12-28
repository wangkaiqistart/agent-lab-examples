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
