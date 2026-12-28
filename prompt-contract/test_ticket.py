import unittest
from unittest.mock import Mock

from ticket import Input, prepare, process


class Contract(unittest.TestCase):
    def test_missing_information(self):
        lookup, propose = Mock(), Mock()
        self.assertEqual(
            process(Input("破损", None, "可申请"), lookup, propose),
            {"step": "ask", "field": "order"},
        )
        lookup.assert_not_called()
        propose.assert_not_called()

    def test_rules_and_version(self):
        data = Input("包裹破损", "A7", "额外内容")
        old, meta = prepare(data, "v1")
        current, now = prepare(data, "v2")
        self.assertEqual(old[1:], current[1:])
        self.assertNotEqual(meta["digest"], now["digest"])
        self.assertNotIn("额外内容", current[0]["content"])
        with self.assertRaises(ValueError):
            prepare(data, "unknown")
        with self.assertRaises(ValueError):
            Input("包裹破损", "A7", "长" * 501)

    def test_model_cannot_approve(self):
        data = Input("破损", "A7", "可申请")
        for action, want in [("draft", "draft"), ("refund", "review")]:
            answer = process(data, lambda _: "delivered", Mock(return_value={"action": action}))
            self.assertEqual(answer["step"], want)
            self.assertNotIn("A7", str(answer["trace"]))
