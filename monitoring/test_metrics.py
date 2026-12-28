import unittest

from metrics import aggregate, alerts, sample


class Metrics(unittest.TestCase):
    def test_gaps(self):
        """中间少一次评估，能用前后两段异常拼出连续告警吗？

        让第 3 次评估缺失，输入时刻为 1、2、4、5、6、7。
        检查所有 firing 时刻，只有 7 应触发，避免把缺测误算成连续异常。
        """
        states = list(alerts((i, 9, 60) for i in (1, 2, 4, 5, 6, 7)))
        self.assertEqual([t for t, state in states if state == "firing"], [7])

    def test_boundary(self):
        self.assertEqual(
            list(alerts([(0, 5, 49), (1, 5, 50), (2, 6, 50)])),
            [(0, "small"), (1, "clear"), (2, "pending")],
        )

    def test_denominators(self):
        values = sample()
        self.assertEqual(values["接管"], (1, 3))
        self.assertEqual(values["模型耗时"], (4, 2))
        self.assertEqual(values["选择正确"], (1, 1))
        self.assertEqual(values["检索命中"], (1, 2))
        self.assertEqual(aggregate([], [], [], [])["模型失败"], (0, 0))

    def test_task_labels_use_the_window_vocabulary(self):
        rows = ["success", "human", "failed", "unknown"]
        totals = aggregate(iter(rows), [], [], [])
        self.assertEqual(totals["成功"], (1, 4))
        self.assertEqual(totals["接管"], (1, 4))
        self.assertEqual(totals["未知"], 1)
        # 另一个练习用 manual 表示接管，不能把它悄悄计为未接管。
        for state in ("ok", "manual", None, False, [], "typo"):
            with self.subTest(state=state), self.assertRaises(ValueError):
                aggregate(["success", state, "unknown"], [], [], [])

    def test_invalid_window(self):
        with self.assertRaises(ValueError):
            list(alerts([(2, 100, 20)]))

    def test_unknown_and_missing_labels(self):
        result = aggregate(["unknown"], [("cancel", 5)], [(True, None)], [([], None)])
        self.assertEqual(result["未知"], 1)
        self.assertEqual(result["接管"], (0, 1))
        for measure in ["选择正确", "检索命中", "模型失败"]:
            self.assertEqual(result[measure], (0, 0))

    def test_model_cancellation_and_labels(self):
        rows = [("error", 1), ("cancelled", 3), ("cancel", 2)]
        totals = aggregate([], rows, [], [])
        self.assertEqual(totals["取消"], 2)
        self.assertEqual(totals["模型失败"], (1, 1))
        self.assertEqual(totals["模型耗时"], (1, 1))
        self.assertEqual(aggregate([], iter(rows), [], []), totals)

    def test_unknown_attempt_or_bad_duration_is_not_a_measurement(self):
        for row in [
            ("unknown", 3),
            ("", 1),
            ("success", -1),
            ("error", float("nan")),
            ("success", float("inf")),
            ("cancel", True),
            ("success", None),
        ]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                aggregate([], [row], [], [])

    def test_counter_types_and_order(self):
        for rows in [[(0, True, 100)], [(2, 9, 60), (1, 9, 60)], [(0, 5, 50.5)]]:
            with self.assertRaises(ValueError):
                list(alerts(rows))
        for tools in [[(True, 2)], [(0, False)]]:
            with self.assertRaises(ValueError):
                aggregate([], [], tools, [])
