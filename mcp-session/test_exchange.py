import unittest

from host import session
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
