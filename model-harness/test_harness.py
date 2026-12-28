import json
import unittest
from unittest.mock import Mock

from harness import ContextBudget, FakeModel, OneTurnLoop, call_with_retry, normalize, sample


class HarnessTests(unittest.TestCase):
    budget = ContextBudget(120, 10, 5, 5)

    def test_sampling_and_retry(self):
        model = FakeModel(TimeoutError(), sample())
        result = OneTurnLoop(model).run("审查", self.budget, 75)
        self.assertEqual(result.step, "run_tests")
        self.assertEqual(len(model.requests), 2)
        self.assertEqual(model.requests[0][0], {"input": "审查", "temperature": 0})

    def test_second_attempt_invalid_action_ends_the_run(self):
        model = FakeModel(TimeoutError(), sample("edit"), sample())
        with self.assertRaises(ValueError):
            OneTurnLoop(model).run("审查 divide", self.budget, 75)
        self.assertEqual(len(model.requests), 2)
        self.assertEqual(
            [request["input"] for request, _ in model.requests], ["审查 divide"] * 2
        )

    def test_bad_action_no_retry(self):
        model = FakeModel(sample("edit"), sample())
        with self.assertRaises(ValueError):
            OneTurnLoop(model).run("审查", self.budget, 60)
        self.assertEqual(len(model.requests), 1)

    def test_strict(self):
        for key, value in [
            ("confidence", 2),
            ("needs_user_input", "false"),
            ("reason", " "),
            ("unsafe", True),
            ("needs_user_input", True),
        ]:
            data = json.loads(sample()["output_text"])
            data[key] = value
            model = FakeModel(dict(status="completed", output_text=json.dumps(data)))
            with self.assertRaises(ValueError):
                OneTurnLoop(model).run("审查", self.budget, 60)

    def test_incomplete(self):
        for reply in [
            dict(sample(), status="incomplete"),
            {"choices": [{"finish_reason": "length"}]},
            {"choices": []},
        ]:
            with self.assertRaises(ValueError):
                normalize(reply)

    def test_chat(self):
        self.assertEqual(
            normalize({"choices": [{"message": {"content": "好"}, "finish_reason": "stop"}]}),
            "好",
        )

    def test_mixed_or_malformed_response_never_becomes_an_action(self):
        for reply in (
            dict(sample(), output=[{"type": "function_call"}]),
            dict(sample(), output=[{"type": "message", "content": [{"type": "refusal"}]}]),
            dict(sample(), tool_calls=[{"id": "unexpected"}]),
            {"choices": [{"finish_reason": "stop", "message": None}]},
            {"choices": [{"finish_reason": "stop", "message": {"content": "好", "function_call": {}}}]},
            {"choices": [None]},
            None,
        ):
            with self.subTest(reply=reply):
                model = FakeModel(reply, sample())
                with self.assertRaises(ValueError):
                    OneTurnLoop(model).run("审查", self.budget, 60)
                self.assertEqual(len(model.requests), 1)

    def test_invalid_budget_or_sampling_never_sends(self):
        send = Mock()
        for bad in (True, "1", None, 10**400, float("nan"), float("inf"), 0):
            with self.assertRaises(ValueError):
                call_with_retry(send, seconds=bad)
        for bad in (True, 1.2, 0):
            with self.assertRaises(ValueError):
                call_with_retry(send, attempts=bad)
        send.assert_not_called()
        model = FakeModel(sample())
        for opts in ({"temperature": True}, {"temperature": 3}, {"top_p": 0}, {"top_p": "0.5"}):
            with self.assertRaises(ValueError):
                OneTurnLoop(model).run("审查", self.budget, 60, **opts)
        with self.assertRaises(ValueError):
            OneTurnLoop(model).run("   ", self.budget, 60)
        self.assertFalse(model.requests)

    def test_window(self):
        self.assertEqual(
            [self.budget.decide(x) for x in (75, 76, 100, 101)],
            ["keep", "summarize", "summarize", "externalize_or_reject"],
        )

    def test_reject_before_call(self):
        model = FakeModel()
        with self.assertRaises(ValueError):
            OneTurnLoop(model).run("审查", self.budget, 101)
        self.assertFalse(model.requests)

    def test_deadline_after_sleep(self):
        """退避前还有时间，醒来时已经超时，还能再发一次吗？

        用可控时钟模拟等待跨过截止时间。
        外层收到 TimeoutError，发送函数只被调用一次。
        单看最终异常会漏掉多发的一次请求。
        """
        times = iter([0, 0, 0.01, 2])
        send = Mock(side_effect=TimeoutError)
        with self.assertRaises(TimeoutError):
            call_with_retry(send, clock=lambda: next(times), wait=lambda _: None)
        self.assertEqual(send.call_count, 1)

    def test_attempts(self):
        send = Mock(side_effect=ConnectionError)
        with self.assertRaises(ConnectionError):
            call_with_retry(send, wait=lambda _: None)
        self.assertEqual(send.call_count, 3)

    def test_permanent(self):
        send = Mock(side_effect=ValueError)
        with self.assertRaises(ValueError):
            call_with_retry(send)
        self.assertEqual(send.call_count, 1)

    def test_no_time_for_sleep(self):
        wait = Mock()
        with self.assertRaises(TimeoutError):
            call_with_retry(Mock(side_effect=TimeoutError), seconds=0.001, wait=wait)
        wait.assert_not_called()


class Inputs(unittest.TestCase):
    def test_real_example_and_bad_suggestion(self):
        from pathlib import Path

        from harness import AgentAction
        from math_utils import divide
        from pydantic import ValidationError

        self.assertEqual(divide(6, 3), 2)
        with self.assertRaises(ZeroDivisionError):
            divide(1, 0)
        with self.assertRaises(ValidationError):
            AgentAction.model_validate_json(
                Path(__file__).with_name("action.json").read_bytes()
            )
