from itertools import count
from unittest import TestCase

test = TestCase()

ids = count(17)


def discover(servers):
    table = {}
    for server, tools in servers:
        for tool in tools:
            key = server + "." + tool
            if key in table:
                raise ValueError("duplicate")
            table[key] = (server, tool)
    return table


def request(table, key, arguments):
    server, remote = table[key]
    return server, {"jsonrpc": "2.0", "id": next(ids), "method": "tools/call",
                    "params": {"name": remote, "arguments": arguments}}

def accept(sent, reply):
    # 先确认回的是这次请求，再看工具有没有报告错误。
    if not isinstance(reply, dict):
        return False
    result = reply.get("result")
    return (reply.get("jsonrpc") == "2.0" and type(reply.get("id")) is int
            and sent["id"] == reply["id"] and "error" not in reply
            and isinstance(result, dict) and isinstance(result.get("content"), list)
            and result.get("isError", False) is False)

table = discover([("docs", ["search"]), ("orders", ["search"])])
server, sent = request(table, "docs.search", {"query": "超时"})
test.assertEqual(server, "docs")
test.assertEqual(sent["params"]["name"], "search")
test.assertNotEqual(table["orders.search"], table["docs.search"])
_, other = request(table, "orders.search", {"query": "超时"})
response = {"jsonrpc": "2.0", "id": other["id"], "result": {"content": []}}
test.assertTrue(accept(other, response))
test.assertFalse(accept(sent, response))
test.assertTrue(accept(sent, dict(response, id=sent["id"])))
test.assertFalse(accept(other, dict(response, error={"code": -32602, "message": "参数错误"})))
test.assertFalse(accept(other, dict(response, result={"content": [], "isError": "false"})))
test.assertFalse(accept(other, dict(response, result={"content": [], "isError": True})))
for check in [lambda: discover([("docs", ["search", "search"])]),
              lambda: request(table, "missing.search", {})]:
    try:
        check()
    except (ValueError, KeyError):
        continue
    raise AssertionError("无效路由")
print("docs.search → search｜两个服务互不混淆｜错号拒绝")
