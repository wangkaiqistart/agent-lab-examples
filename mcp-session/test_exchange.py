import io
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from host import Host, session
from server import dispatch


class Exchange(unittest.TestCase):
    def test_paths(self):
        """缺少订单号和订单不存在，都需要发往服务端吗？

        比较每次调用前后的计数。
        有效查询返回 pending，缺参在本地拒绝且计数不变，未知订单返回 MCP_TOOL_ERROR 并多出一次请求。
        """
        with session() as h:
            for i, (params, expect, count) in enumerate(
                [
                    ({"order_id": "ord_1001"}, "pending", 1),
                    ({}, "INVALID_ARGUMENT", 0),
                    ({"order_id": "other"}, "MCP_TOOL_ERROR", 1),
                ]
            ):
                before = h.calls
                msg = h.invoke(f"c{i}", "orders_get_order", params)
                self.assertEqual(
                    msg, {"role": "tool", "tool_call_id": f"c{i}", "content": expect}
                )
                self.assertEqual(h.calls - before, count)
        self.assertEqual(h.process.returncode, 0)

    def test_unknown(self):
        with session() as h:
            self.assertEqual(h.invoke("c", "orders_write", {})["content"], "TOOL_NOT_FOUND")
            self.assertEqual(h.calls, 0)

    def test_service_checks_again(self):
        with self.assertRaises(ValueError):
            dispatch(
                "tools/call",
                {"name": "get_order", "arguments": {"order_id": "ord_1001", "extra": 1}},
            )

    def test_wrong_alias_stays_local(self):
        with session() as host:
            for name in ("orders__get_order", "orders.get_order", "east__get_order"):
                reply = host.invoke("c9", name, {"order_id": "ord_1001"})
                self.assertEqual(reply["content"], "TOOL_NOT_FOUND")
            self.assertEqual(host.calls, 0)

    def test_protocol_error_is_not_a_business_result(self):
        with session() as host:
            with self.assertRaisesRegex(ValueError, "协议响应异常"):
                host.request("tools/call", {"name": "get_order", "arguments": None})
            self.assertEqual(
                host.invoke("c8", "orders_get_order", {"order_id": "ord_1001"})["content"],
                "pending",
            )

    def test_protocol_envelope(self):
        for changed in ({"id": True}, {"id": 7}, {"jsonrpc": "1.0"}, {"result": None}):
            frame = {"jsonrpc": "2.0", "id": 1, "result": {}, **changed}
            host = Host(
                SimpleNamespace(stdin=io.StringIO(), stdout=io.StringIO(json.dumps(frame)))
            )
            with self.assertRaisesRegex(ValueError, "协议响应异常"):
                host.request("tools/list", {})

    def test_bad_output_does_not_become_an_order_status(self):
        with session() as host:
            for result in ({"isError": "false"}, {"content": [1]}, {"content": None}):
                with patch.object(host, "request", return_value=result):
                    reply = host.invoke("c0", "orders_get_order", {"order_id": "ord_1001"})
                self.assertEqual(reply["content"], "INVALID_OUTPUT")
                self.assertEqual(reply["tool_call_id"], "c0")
