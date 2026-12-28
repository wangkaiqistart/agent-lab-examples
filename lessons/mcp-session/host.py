from unittest import TestCase

test = TestCase()

class Server:
    def __init__(self, orders):
        self.orders, self.count = orders, 0

    def list_tools(self):
        return ["get_order"]

    def call_tool(self, name, order):
        self.count += 1
        test.assertEqual(name, "get_order")
        return self.orders.get(order, "NOT_FOUND")

servers = {"east": Server({"A": "已发货"}), "west": Server({})}
routes = {f"{key}__{name}": (key, name)
          for key, server in servers.items() for name in server.list_tools()}

def invoke(cid, visible, order, allowed):
    if visible not in routes or visible not in allowed:
        return cid, "LOCAL_DENIED"
    key, remote = routes[visible]
    return cid, servers[key].call_tool(remote, order)

test.assertEqual(invoke("a", "east__get_order", "A", set()), ("a", "LOCAL_DENIED"))
test.assertEqual(servers["east"].count, 0)
test.assertEqual(invoke("b", "east__get_order", "A", routes.keys()), ("b", "已发货"))
test.assertEqual(invoke("c", "west__get_order", "A", routes.keys()), ("c", "NOT_FOUND"))
test.assertEqual([s.count for s in servers.values()], [1, 1])
print("本地拒绝 0 次远调，成功与业务失败共 2 次")
