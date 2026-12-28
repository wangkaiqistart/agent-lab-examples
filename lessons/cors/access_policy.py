from unittest import TestCase

test = TestCase()

def read_order(credential, origin, now):
    headers = {}
    if origin == "https://app.example":
        headers["Access-Control-Allow-Origin"] = origin
    # 用固定的认证结果代替实际令牌验证。客户端不能提供用户身份。
    identity = {"alice": ("u1", 20), "bob": ("u2", 20)}.get(credential)
    if identity is None or now >= identity[1]:
        return 401, headers, None
    order = {"owner": "u1", "status": "在途"}
    if identity[0] != order["owner"]:
        return 403, headers, None
    return 200, headers, {"status": order["status"]}

origin = "https://app.example"
test.assertEqual(read_order("alice", origin, 19)[2], {"status": "在途"})
test.assertEqual(read_order("alice", origin, 20)[0], 401)
test.assertEqual(read_order(None, origin, 1)[0], 401)
test.assertEqual(read_order("bob", origin, 1), (403, {"Access-Control-Allow-Origin": origin}, None))
test.assertEqual(read_order("alice", "https://other.example", 2)[1], {})
print("正常 200｜过期 401｜跨用户 403｜未授权来源无跨域头")
