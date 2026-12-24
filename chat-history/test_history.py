import unittest

from alignment import align, calls, results
from amount import check
from chat import incomplete, reply, sent


class Messages(unittest.TestCase):
    def test_same_answer_missing_history(self):
        """两次回答一模一样，能说明两次都传了历史消息吗？

        比较替身收到的两份请求，只有一份包含 A7，但两次回复相同。
        应断言请求中实际出现的证据，避免从最终文本倒推上下文。
        """
        self.assertEqual(reply, incomplete)
        self.assertTrue(any("A7" in row["content"] for row in sent[1]))
        self.assertFalse(any("A7" in row["content"] for row in sent[2]))

    def test_order(self):
        self.assertEqual(align(calls, results), align(calls, results[::-1]))
        self.assertEqual(align(calls, results + results), "duplicate")
        self.assertEqual(align(calls, []), "unmatched")

    def test_swapped_inputs(self):
        self.assertTrue(check(62, 9, 8, 10))
        self.assertFalse(check(62, 8, 9, 10))
