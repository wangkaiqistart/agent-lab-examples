from unittest import TestCase
from unittest.mock import Mock

from fastapi.testclient import TestClient
from gateway import BACKUP, PRIMARY, QUERY, FakeProvider, create_app

BODY = {"model": PRIMARY, "messages": [{"role": "user", "content": "出差打车费能报销吗？"}]}
SCHEMA = {
    "type": "object",
    "required": ["query"],
    "properties": {"query": {"type": "string", "minLength": 1}},
}


class TestGateway(TestCase):
    def setUp(self):
        self.wait = Mock()

    def api(self, *args):
        return TestClient(create_app(FakeProvider(*args), self.wait))

    def test_first_success(self):
        c = self.api([TimeoutError(), TimeoutError(), QUERY])
        r = c.post("/v1/llm", json=dict(BODY, response_schema=SCHEMA))
        self.assertEqual(r.json()["parsed"]["query"], "差旅交通费报销条件")
        row = c.get("/v1/traces").json()[0]
        self.assertEqual(r.json()["request_id"], row["request_id"])
        self.assertEqual(row["attempts"], [PRIMARY, PRIMARY, BACKUP])
        self.assertEqual(row["usage"], {"input_tokens": 11, "output_tokens": 7})
        self.wait.assert_called_once_with(0.1)

    def test_mixed_connection_failures_switch_to_backup(self):
        client = self.api([ConnectionError(), TimeoutError(), QUERY])
        reply = client.post("/v1/llm", json=dict(BODY, response_schema=SCHEMA))
        self.assertEqual(reply.status_code, 200)
        self.assertEqual(reply.json()["parsed"]["query"], "差旅交通费报销条件")
        row = client.get("/v1/traces").json()[0]
        self.assertEqual(row["attempts"], [PRIMARY, PRIMARY, BACKUP])
        self.wait.assert_called_once_with(0.1)

    def test_exhausted(self):
        c = self.api([TimeoutError()] * 4)
        self.assertEqual(c.post("/v1/llm", json=BODY).status_code, 503)
        self.assertEqual(
            c.get("/v1/traces").json()[0]["attempts"], [PRIMARY, PRIMARY, BACKUP, BACKUP]
        )

    def test_invalid_and_bad_type(self):
        for content, err in [
            ("纯文本", "invalid_json"),
            ('{"query":7}', "schema_validation_failed"),
            ('{"query":"   "}', "schema_validation_failed"),
            ('{"query":"报销","extra":true}', "schema_validation_failed"),
        ]:
            c = self.api([content])
            r = c.post("/v1/llm", json=dict(BODY, response_schema=SCHEMA))
            self.assertEqual((r.status_code, r.json()["detail"]), (502, err))
            row = c.get("/v1/traces").json()[0]
            self.assertEqual((row["status"], row["attempts"]), ("failed", [PRIMARY]))

    def test_no_call(self):
        c = self.api()
        self.assertEqual(c.post("/v1/llm", json=dict(BODY, extra=True)).status_code, 422)
        self.assertEqual(c.post("/v1/llm", json=dict(BODY, model="other")).status_code, 400)
        self.assertEqual(c.get("/v1/traces").json()[0]["attempts"], [])

    def test_exact_schema_before_provider(self):
        provider = FakeProvider()
        provider.complete = Mock(wraps=provider.complete)
        with TestClient(create_app(provider, self.wait)) as client:
            for size in (True, 1.0, "1", 0):
                with self.subTest(size=size):
                    schema = dict(
                        SCHEMA, properties={"query": {"type": "string", "minLength": size}}
                    )
                    r = client.post("/v1/llm", json=dict(BODY, response_schema=schema))
                    self.assertEqual(
                        (r.status_code, r.json()["detail"]), (422, "unsupported_schema")
                    )
                    self.assertEqual(client.get("/v1/traces").json()[-1]["attempts"], [])
            provider.complete.assert_not_called()
            # 字段的书写顺序不影响协议。整数 1 与布尔值 true 不能混用。
            valid = dict(reversed(list(SCHEMA.items())))
            r = client.post("/v1/llm", json=dict(BODY, response_schema=valid))
            self.assertEqual(r.status_code, 200)
            provider.complete.assert_called_once()

    def test_partial(self):
        """状态码是 200，为什么仍要检查最后一个事件？

        主路由输出半句后超时。
        响应中出现 response.failed，备用文本没有出现。
        用响应头里的请求编号核对轨迹，其中只有主路由的一次尝试。
        """
        c = self.api([], [["半句", TimeoutError()], ["不应出现"]])
        r = c.post("/v1/llm/stream", json=BODY)
        self.assertEqual(r.status_code, 200)
        self.assertIn("response.failed", r.text)
        self.assertNotIn("不应出现", r.text)
        row = c.get("/v1/traces").json()[0]
        self.assertEqual(
            (row["request_id"], row["status"], row["attempts"]),
            (r.headers["X-Request-ID"], "failed", [PRIMARY]),
        )

    def test_before_output(self):
        c = self.api([], [["", TimeoutError()], ["完整"]])
        r = c.post("/v1/llm/stream", json=BODY)
        self.assertIn("response.completed", r.text)
        self.assertEqual(c.get("/v1/traces").json()[0]["attempts"], [PRIMARY, BACKUP])

    def test_empty_stream_does_not_trigger_transport_fallback(self):
        for parts in ([], [""]):
            c = self.api([], [parts, ["不应出现"]])
            result = c.post("/v1/llm/stream", json=BODY)
            self.assertIn("response.failed", result.text)
            self.assertIn("empty", result.text)
            self.assertNotIn("不应出现", result.text)
            self.assertEqual(c.get("/v1/traces").json()[0]["attempts"], [PRIMARY])

    def test_prompt(self):
        c = self.api()
        prompt = dict(name="knowledge_decision", version="v1", variables={})
        self.assertEqual(c.post("/v1/llm", json=dict(BODY, prompt=prompt)).status_code, 400)
        prompt["variables"] = {"product_name": "差旅助手"}
        self.assertEqual(c.post("/v1/llm", json=dict(BODY, prompt=prompt)).status_code, 200)

    def test_stream_refuses_schema(self):
        self.assertEqual(
            self.api()
            .post("/v1/llm/stream", json=dict(BODY, response_schema=SCHEMA))
            .status_code,
            422,
        )


class ExampleRequest(TestCase):
    def test_supplied_request(self):
        from pathlib import Path

        from gateway import create_app

        with TestClient(create_app()) as client:
            r = client.post(
                "/v1/llm",
                content=Path(__file__).with_name("request.json").read_bytes(),
                headers={"Content-Type": "application/json"},
            )
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.json()["parsed"]["query"], "差旅交通费报销条件")
