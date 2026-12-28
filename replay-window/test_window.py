import unittest

from window import Stream


class Window(unittest.TestCase):
    def setUp(self):
        self.stream = Stream("chat", "job")
        for value in "ABCD":
            self.stream.publish(value)

    def test_evicted_cursor(self):
        """两个游标都收到 C、D，为什么只有一个需要补历史？

        从序号 1 续订会缺一条，从序号 2 续订没有缺口，从序号 4 续订收到空列表。
        必须同时核对缺口与返回内容。
        """
        self.assertEqual(self.stream.resume("chat", "job", 1)[:2], (1, ["C", "D"]))
        self.assertEqual(self.stream.resume("chat", "job", 2)[:2], (0, ["C", "D"]))
        self.assertEqual(self.stream.resume("chat", "job", 4)[:2], (0, []))

    def test_wrong_scope(self):
        with self.assertRaises(LookupError):
            self.stream.resume("other", "job", 1)
        with self.assertRaises(ValueError):
            self.stream.resume("chat", "job", 5)

    def test_repeat_disconnect_keeps_final_snapshot(self):
        self.stream.disconnect("cancel")
        for policy in ("cancel", "continue"):
            self.stream.disconnect(policy)
            self.assertEqual(self.stream.resume("chat", "job", 1), (1, ["C", "D"], "cancelled"))
            with self.assertRaises(ValueError):
                self.stream.publish("E")

    def test_missing_prefix_must_come_from_another_source(self):
        before = self.stream.last, list(self.stream.events)
        missing, suffix, _ = self.stream.resume("chat", "job", 1)
        self.assertEqual(missing, 1)
        self.assertNotEqual("A" + "".join(suffix), "ABCD")
        # 这里只用独立样本代表外部历史，窗口本身找不回 B。
        prior = "AB"
        self.assertEqual(prior + "".join(suffix), "ABCD")
        self.assertEqual((self.stream.last, list(self.stream.events)), before)
        with self.assertRaises(ValueError):
            self.stream.resume("chat", "job", -1)

    def test_cancel(self):
        self.stream.disconnect("continue")
        self.assertEqual(self.stream.publish("E"), 5)
        self.stream.disconnect("cancel")
        with self.assertRaises(ValueError):
            self.stream.publish("F")
