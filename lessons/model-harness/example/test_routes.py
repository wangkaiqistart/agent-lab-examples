"""在解压后的 example/ 内运行 python3 -m unittest -v。所有输入均为离线样本。"""

import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from pydantic import ValidationError

from model_call import ModelOptions, ModelRequest, call_with_policy
from patch_plan import PatchPlan, propose
from protocols import FakeDeepSeek, FakeOpenAIResponses, chat, responses
from ticket_route import TicketRoute, parse_route, route_ticket

ADAPTERS = [(FakeDeepSeek, chat), (FakeOpenAIResponses, responses)]
TICKET = "客户重置密码后仍无法登录"
NORMAL = {"queue": "account", "priority": "normal", "reason": TICKET}
HIGH = dict(NORMAL, priority="high", reason="感觉这个比较急")
BLANK = dict(HIGH, reason=" " * 5)
CASE = (
    "登录请求缺少密码字段时返回了 500",
    "Python 登录服务",
    'password = payload.get("password")\npassword.strip()',
)
PLAN = {
    "action": "edit",
    "file_path": "tests/test_login.py",
    "reason": "补一个失败用例",
    "risk": "low",
}


class CallTests(TestCase):
    def test_completed_envelope_requires_completed_messages(self):
        # 即使前一条消息已经能解析出合法工单，也得先检查整份回执。
        for status in ("completed", "incomplete", "in_progress", None):
            with self.subTest(status=status):
                raw = responses(NORMAL)
                raw["output"].insert(0, {"type": "reasoning"})
                raw["output"].append({"type": "message", "status": status, "content": []})
                provider = FakeOpenAIResponses(raw)
                run = route_ticket(provider, TICKET)
                self.assertEqual(len(provider.requests), 1)
                if status == "completed":
                    self.assertEqual(run.value.model_dump(), NORMAL)
                else:
                    self.assertEqual(run.error, "incomplete")
                    self.assertIsNone(run.value)
                    self.assertEqual(run.history[0].request_id, "responses-1")

    def test_two_shapes_one_decision(self):
        for adapter, reply in ADAPTERS:
            with self.subTest(adapter=adapter.__name__):
                provider = adapter(reply(NORMAL, request_id="request-1"))
                run = route_ticket(provider, TICKET)
                self.assertIsNone(run.error)
                self.assertEqual(run.value.model_dump(), NORMAL)
                self.assertEqual(len(run.history), 1)
                self.assertEqual(run.history[0].request_id, "request-1")
                self.assertTrue(run.trace_id)
                body, timeout = provider.requests[0]
                self.assertGreater(timeout, 0)
                self.assertNotIn("top_p", body)
                if adapter is FakeDeepSeek:
                    self.assertEqual(body["messages"][1]["content"], TICKET)
                    self.assertEqual(body["max_tokens"], 128)
                    self.assertEqual(
                        (run.history[0].stop_reason, run.history[0].usage), ("stop", 51)
                    )
                else:
                    self.assertEqual(body["input"], TICKET)
                    self.assertEqual(body["max_output_tokens"], 128)
                    self.assertEqual(
                        (run.history[0].stop_reason, run.history[0].usage), ("completed", 48)
                    )

    def test_blank_and_unknown_fields_are_not_accepted(self):
        for raw in [
            BLANK,
            dict(NORMAL, approved=True),
            dict(NORMAL, queue="finance"),
            dict(NORMAL, reason="短"),
            dict(NORMAL, reason="长" * 121),
        ]:
            with self.assertRaises(ValidationError):
                TicketRoute(**raw)
        self.assertEqual(
            parse_route(chat(NORMAL)["choices"][0]["message"]["content"]).queue, "account"
        )

    def test_high_needs_trusted_evidence(self):
        for adapter, reply in ADAPTERS:
            for flag in (False, "true", True):
                run = route_ticket(adapter(reply(HIGH)), TICKET, incident_confirmed=flag)
                self.assertEqual(len(run.history), 1)
                self.assertEqual(run.error, None if flag is True else "needs_review")
                self.assertEqual(run.value is not None, flag is True)

    def test_correction_preserves_task_and_records_each_attempt(self):
        for adapter, reply in ADAPTERS:
            provider = adapter(TimeoutError(), reply(BLANK), reply(HIGH, request_id="fixed"))
            pauses = []
            run = route_ticket(provider, TICKET, wait=pauses.append)
            self.assertEqual(
                [r.error_code for r in run.history],
                ["timeout", "reason: string_too_short", None],
            )
            self.assertIsNone(run.history[0].usage)
            self.assertEqual(run.error, "needs_review")
            self.assertEqual(len(pauses), 1)
            self.assertEqual(provider.requests[0][0], provider.requests[1][0])
            self.assertIn("reason: string_too_short", str(provider.requests[2][0]))
            self.assertIn(TICKET, str(provider.requests[2][0]))

    def test_only_one_correction_even_with_spare_attempts(self):
        for adapter, reply in ADAPTERS:
            rejected = route_ticket(adapter(reply(BLANK), reply(BLANK)), TICKET, attempts=6)
            self.assertEqual(rejected.error, "reason: string_too_short")
            self.assertIsNone(rejected.value)
            self.assertEqual(len(rejected.history), 2)
            provider = adapter(reply(dict(NORMAL, queue="finance")), reply(NORMAL))
            repaired = route_ticket(provider, TICKET)
            self.assertEqual(repaired.value.queue, "account")
            self.assertIn("queue: literal_error", str(provider.requests[-1][0]))

    def test_bad_json_can_be_corrected(self):
        raw = chat(NORMAL)
        raw["choices"][0]["message"]["content"] = "{"
        run = route_ticket(FakeDeepSeek(raw, chat(NORMAL)), TICKET)
        self.assertEqual(run.history[0].error_code, "JSON: json_invalid")
        self.assertIsNone(run.error)

    def test_partial_refusal_empty_and_tool_outputs_stop(self):
        denied = responses(NORMAL)
        denied["output"][0]["content"].append({"type": "refusal", "refusal": "拒绝"})
        tool = chat(NORMAL)
        tool["choices"][0]["message"]["tool_calls"] = [{"id": "c1"}]
        legacy = chat(NORMAL)
        legacy["choices"][0]["message"]["function_call"] = {}
        empty = responses(NORMAL)
        empty["output"] = []
        for provider, expected in [
            (FakeDeepSeek(chat(NORMAL, stop="length")), "truncated"),
            (FakeOpenAIResponses(responses(NORMAL, status="incomplete")), "incomplete"),
            (FakeOpenAIResponses(denied), "refusal"),
            (FakeDeepSeek(tool), "tool_call"),
            (FakeDeepSeek(legacy), "tool_call"),
            (FakeOpenAIResponses(empty), "empty"),
            (FakeDeepSeek({"choices": []}), "malformed"),
            (FakeDeepSeek(dict(chat(NORMAL), usage="bad")), "malformed"),
            (FakeOpenAIResponses(None), "malformed"),
        ]:
            run = route_ticket(provider, TICKET)
            self.assertEqual((run.error, len(run.history), run.value), (expected, 1, None))

    def test_timeouts_auth_and_backoff(self):
        for adapter, reply in ADAPTERS:
            provider = adapter(TimeoutError(), reply(NORMAL))
            run = route_ticket(provider, TICKET, wait=lambda _: None)
            self.assertEqual(len(run.history), 2)
            self.assertEqual(run.value.queue, "account")
            auth = route_ticket(adapter({"http_status": 401}), TICKET)
            self.assertEqual((len(auth.history), auth.error), (1, "auth"))
            pauses = []
            exhausted = route_ticket(adapter(*[TimeoutError()] * 3), TICKET, wait=pauses.append)
            self.assertEqual((exhausted.error, len(exhausted.history)), ("timeout", 3))
            self.assertEqual(len(pauses), 2)
            self.assertLess(pauses[0], pauses[1])

    def test_shared_limit_and_retry_after(self):
        for adapter, reply in ADAPTERS:
            pauses = []
            provider = adapter(
                {"http_status": 429, "retry_after": 0.3}, {"http_status": 503}, reply(BLANK)
            )
            run = route_ticket(provider, TICKET, wait=pauses.append)
            self.assertEqual(pauses[0], 0.3)
            self.assertEqual(
                [r.error_code for r in run.history],
                ["rate_limited", "overloaded", "reason: string_too_short"],
            )
            self.assertIsNone(run.value)
            provider = adapter({"http_status": 429, "retry_after": 5})
            run = route_ticket(provider, TICKET, wait=self.fail)
            self.assertEqual(run.error, "deadline")

    def test_recheck_deadline_after_wait_and_after_return(self):
        times = iter([0, 0, 0, 0, 2])
        provider = FakeDeepSeek(TimeoutError())
        run = route_ticket(provider, TICKET, wait=lambda _: None, clock=times.__next__)
        self.assertEqual((len(run.history), run.error), (1, "deadline"))
        times = iter([0, 0, 2])
        late = route_ticket(FakeDeepSeek(chat(NORMAL)), TICKET, clock=times.__next__)
        self.assertEqual((late.value, late.error), (None, "deadline"))

    def test_input_and_option_checks_precede_request(self):
        provider = FakeDeepSeek()
        for opts in (
            ModelOptions(temperature=-1),
            ModelOptions(top_p=0),
            ModelOptions(max_tokens=0),
        ):
            with self.assertRaises(ValueError):
                call_with_policy(provider, ModelRequest("规则", "任务", opts), TicketRoute)
        for kw in ({"seconds": 0}, {"attempts": 0}, {"seconds": float("nan")}):
            with self.assertRaises(ValueError):
                route_ticket(provider, TICKET, **kw)
        over = call_with_policy(provider, ModelRequest("规", "字" * 800), TicketRoute)
        self.assertEqual(over.error, "input_budget")
        self.assertEqual(provider.requests, [])
        allowed = FakeDeepSeek(chat(NORMAL))
        ok = call_with_policy(allowed, ModelRequest("规", "字" * 799), TicketRoute)
        self.assertIsNone(ok.error)
        self.assertEqual(len(allowed.requests), 1)

    def test_feedback_consumes_input_budget(self):
        provider = FakeDeepSeek(chat(BLANK))
        run = route_ticket(provider, TICKET, count=lambda s: 401 if "请修正" in s else 400)
        self.assertEqual((run.error, len(provider.requests)), ("input_budget", 1))

    def test_bad_parameters_before_sending(self):
        provider = FakeDeepSeek()
        for ticket in ("", "  ", None, 10):
            with self.assertRaises(ValueError):
                route_ticket(provider, ticket)
        for seconds in (True, "1", None, 10**400, float("inf")):
            with self.assertRaises(ValueError):
                route_ticket(provider, TICKET, seconds=seconds)
        for options in (
            ModelOptions(temperature=True),
            ModelOptions(top_p=True),
            ModelOptions(temperature="1"),
            ModelOptions(top_p=float("nan")),
        ):
            with self.assertRaises(ValueError):
                call_with_policy(provider, ModelRequest("规则", TICKET, options), TicketRoute)
        self.assertEqual(provider.requests, [])

    def test_malformed_metadata_never_retries(self):
        for adapter, reply in ADAPTERS:
            for raw in (
                {"http_status": []},
                {"http_status": True},
                *(
                    {"http_status": 429, "retry_after": bad}
                    for bad in (None, "2", -1, True, 10**400, float("nan"), float("inf"))
                ),
                dict(reply(NORMAL), usage={"total_tokens": -2}),
                dict(reply(NORMAL), usage={"total_tokens": False}),
            ):
                with self.subTest(adapter=adapter.__name__, raw=raw):
                    provider = adapter(raw, reply(NORMAL))
                    run = route_ticket(provider, TICKET, wait=self.fail)
                    self.assertEqual(
                        (run.error, run.value, len(run.history)), ("malformed", None, 1)
                    )


class PlanTests(TestCase):
    def test_plan_shares_retry_and_stop_policy(self):
        for adapter, reply in ADAPTERS:
            pauses = []
            provider = adapter(
                TimeoutError(), {"http_status": 429, "retry_after": 0.2}, reply(PLAN)
            )
            run = propose(provider, *CASE, wait=pauses.append)
            self.assertEqual(
                [h.error_code for h in run.history], ["timeout", "rate_limited", None]
            )
            self.assertEqual(pauses[1], 0.2)
            self.assertEqual(run.value.file_path, PLAN["file_path"])
            blocked = reply(PLAN)
            if adapter is FakeDeepSeek:
                blocked["choices"][0]["message"]["refusal"] = "拒答"
            else:
                blocked["output"][0]["content"].append({"type": "refusal", "refusal": "拒答"})
            run = propose(adapter(blocked, reply(PLAN)), *CASE, wait=self.fail)
            self.assertEqual((run.error, run.value, len(run.history)), ("refusal", None, 1))

    def test_edit_is_a_plan_only(self):
        for adapter, reply in ADAPTERS:
            with patch.object(Path, "write_text", side_effect=AssertionError("不允许写文件")):
                run = propose(adapter(reply(PLAN)), *CASE)
            self.assertEqual(run.value.model_dump(), PLAN)
            self.assertIsNone(run.error)

    def test_missing_path_is_named_and_repaired(self):
        for adapter, reply in ADAPTERS:
            partial = PLAN.copy()
            del partial["file_path"]
            provider = adapter(reply(partial), reply(PLAN))
            run = propose(provider, *CASE)
            self.assertEqual(run.value.file_path, "tests/test_login.py")
            payload = provider.requests[1][0]
            if adapter is FakeDeepSeek:
                rules, task = (item["content"] for item in payload["messages"])
            else:
                rules, task = payload["instructions"], payload["input"]
            self.assertIn("file_path: value_error", rules)
            restored = json.loads(task)
            self.assertEqual(
                (restored["problem"], restored["summary"], restored["snippet"]), CASE
            )

    def test_only_known_paths_and_contract_values(self):
        for path in (
            "",
            None,
            "undeclared.py",
            "../login.py",
            "/src/login.py",
            "C:\\src\\login.py",
        ):
            with self.assertRaises(ValidationError):
                PatchPlan(**dict(PLAN, file_path=path))
        for bad in [
            {"action": "apply"},
            {"risk": "urgent"},
            {"reason": " "},
            {"reason": "x" * 501},
        ]:
            with self.assertRaises(ValidationError):
                PatchPlan(**(PLAN | bad))

    def test_non_edit_actions_do_not_require_a_path(self):
        for action in ("ask_user", "finish"):
            value = {"action": action, "reason": "确认缺少密码时的预期行为", "risk": "low"}
            for adapter, reply in ADAPTERS:
                run = propose(adapter(reply(value)), *CASE)
                self.assertEqual(run.value.action, action)
                self.assertIsNone(run.value.file_path)
