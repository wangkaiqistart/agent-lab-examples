from types import MappingProxyType
from unittest import TestCase

test = TestCase()

writes = []
def v1(title):
    writes.append(title)
    return "ticket-1"

registry = {"create_ticket": v1}
snapshot = MappingProxyType(registry.copy())
registry["create_ticket"] = lambda title: "ticket-2"

def invoke(cid, name, args, permissions):
    result = {"tool_call_id": cid}
    if name not in snapshot:
        return result | {"error": "UNKNOWN_TOOL"}
    if type(args) is not dict or set(args) != {"title"}:
        return result | {"error": "INVALID_INPUT"}
    if type(args["title"]) is not str or not args["title"].strip():
        return result | {"error": "INVALID_TITLE"}
    if "ticket:write" not in permissions:
        return result | {"error": "DENIED"}
    return result | {"id": snapshot[name](args["title"].strip())}

write = {"ticket:write"}
args = {"title": "物流异常"}
test.assertEqual(invoke("a", "create_ticket", args, write), {"tool_call_id": "a", "id": "ticket-1"})
test.assertEqual(invoke("b", "create_ticket", args, set()), {"tool_call_id": "b", "error": "DENIED"})
for cid, name, payload, code in [
    ("c", "create_ticket", args | {"approved": True}, "INVALID_INPUT"),
    ("d", "create_ticket", {"title": "   "}, "INVALID_TITLE"),
    ("e", "unknown", args, "UNKNOWN_TOOL"),
]:
    test.assertEqual(invoke(cid, name, payload, write), {"tool_call_id": cid, "error": code})
test.assertEqual(writes, ["物流异常"])
print(f"旧版执行 {len(writes)} 次，越权和非法参数执行 0 次")
