import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from fastapi.testclient import TestClient
from router import Router
from service import create_app, history

CHAT = "/v1/chat/completions"
RESP = "/v1/responses"
HEAD = {"X-Demo-User": "reader"}
BODY = {"messages": [{"role": "user", "content": "隐私正文"}]}
OK = '{"risk":"low"}'


class ServiceTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "usage.sqlite"
        self.send = Mock(return_value=OK)
        self.c = TestClient(create_app(self.db, self.send, "reader", limit=2))
        self.addCleanup(self.c.close)

    def test_ledger(self):
        """一个请求最终成功，为什么数据库里有三条记录？

        模拟两次主路由超时和一次备用路由成功。
        逐行核对相同请求编号、模板 v2 和尝试顺序，再确认记录中没有待审的隐私正文。
        """
        self.send.side_effect = [TimeoutError(), TimeoutError(), OK]
        r = self.c.post(CHAT, json=dict(BODY, version="v2"), headers=HEAD)
        self.assertEqual(
            history(self.db),
            [
                (r.headers["X-Request-ID"], name, status, "v2")
                for name, status in [
                    ("primary", "timeout"),
                    ("primary", "timeout"),
                    ("spare", "ok"),
                ]
            ],
        )
        self.assertNotIn("隐私正文", str(history(self.db)))

    def test_auth_and_limit(self):
        self.assertEqual(self.c.post(CHAT, json=BODY).status_code, 401)
        self.assertEqual(
            [
                self.c.post(RESP, json={"input": "任务"}, headers=HEAD).status_code
                for _ in range(3)
            ],
            [200, 200, 429],
        )
        self.assertEqual(self.send.call_count, 2)

    def test_repair(self):
        self.send.side_effect = ["{}", OK]
        self.assertEqual(self.c.post(CHAT, json=BODY, headers=HEAD).status_code, 200)
        self.assertIn("feedback", self.send.call_args.args[1])
        self.assertEqual([r[2] for r in history(self.db)], ["invalid", "ok"])

    def test_repair_after_transport_retry(self):
        self.send.side_effect = [TimeoutError(), '{"risk":"medium"}', OK]
        r = self.c.post(CHAT, json=BODY, headers=HEAD)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(
            history(self.db),
            [
                (r.headers["X-Request-ID"], "primary", state, "v1")
                for state in ("timeout", "invalid", "ok")
            ],
        )
        self.assertEqual(self.send.call_count, 3)
        self.assertIn("feedback", self.send.call_args.args[1])

    def test_repair_timeout_stops_without_fallback(self):
        self.send.side_effect = [TimeoutError(), "{}", TimeoutError(), OK]
        r = self.c.post(CHAT, json=BODY, headers=HEAD)
        self.assertEqual((r.status_code, r.json()["detail"]), (503, "repair_timeout"))
        self.assertEqual(self.send.call_count, 3)
        self.assertEqual(
            history(self.db),
            [
                (r.headers["X-Request-ID"], "primary", state, "v1")
                for state in ("timeout", "invalid", "repair_timeout")
            ],
        )

    def test_no_third_repair(self):
        self.send.side_effect = ["{}", "{}", OK]
        self.assertEqual(self.c.post(CHAT, json=BODY, headers=HEAD).status_code, 422)
        self.assertEqual(self.send.call_count, 2)

    def test_error_request_id_matches_only_its_own_attempts(self):
        self.send.side_effect = ["{}", "{}", *[TimeoutError()] * 4]
        first = self.c.post(CHAT, json=BODY, headers=HEAD)
        second = self.c.post(CHAT, json=BODY, headers=HEAD)
        self.assertEqual([first.status_code, second.status_code], [422, 503])
        for response, expected in ((first, ["invalid"] * 2), (second, ["timeout"] * 4)):
            rid = response.headers["X-Request-ID"]
            self.assertEqual([row[2] for row in history(self.db) if row[0] == rid], expected)
        self.assertNotEqual(first.headers["X-Request-ID"], second.headers["X-Request-ID"])
        self.assertNotIn("隐私正文", str(history(self.db)))

    def test_responses_cannot_use_chat_only_spare(self):
        self.send.side_effect = [TimeoutError(), TimeoutError(), OK]
        first = self.c.post(RESP, json={"input": "审查"}, headers=HEAD)
        second = self.c.post(RESP, json={"input": "审查"}, headers=HEAD)
        self.assertEqual(first.status_code, 503)
        self.assertEqual(second.json()["detail"], "no_route")
        self.assertNotIn("X-Request-ID", second.headers)
        self.assertEqual(self.send.call_count, 2)
        self.assertEqual(
            history(self.db),
            [(first.headers["X-Request-ID"], "primary", "timeout", "v1")] * 2,
        )

    def test_stream(self):
        self.send.return_value = ["开头", TimeoutError()]
        r = self.c.post(CHAT, json=dict(BODY, stream=True), headers=HEAD)
        self.assertIn("event: failed", r.text)
        self.assertNotIn("[DONE]", r.text)
        self.send.assert_called_once()
        self.assertEqual(history(self.db)[0][2], "interrupted")

    def test_invalid_template(self):
        self.assertEqual(
            self.c.post(CHAT, json=dict(BODY, version="v3"), headers=HEAD).status_code, 422
        )
        self.send.assert_not_called()

    def test_cooldown(self):
        router = Router()
        for _ in range(2):
            router.observe("primary", False, 10)
        self.assertEqual(router.candidates("smart", "responses", 39), [])
        self.assertEqual(router.candidates("smart", "chat", 39), ["spare"])
        self.assertEqual(router.candidates("smart", "responses", 40), ["primary"])

    def test_wrong_protocol_never_selects_a_route(self):
        self.assertEqual(self.c.post(RESP, json=BODY, headers=HEAD).status_code, 422)
        self.assertEqual(
            self.c.post(CHAT, json={"input": "任务"}, headers=HEAD).status_code, 422
        )
        self.send.assert_not_called()


class SampleClient(unittest.TestCase):
    def test_client(self):
        from client import review

        with TemporaryDirectory() as folder:
            self.assertEqual(review(Path(folder) / "ledger.db"), OK)
