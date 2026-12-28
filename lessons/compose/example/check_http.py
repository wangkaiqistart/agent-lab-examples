"""仅用于自己刚启动的本机练习栈。创建一条随机命名的测试配置，最后只删除该条。"""

import json
import sys
from http.client import HTTPConnection
from uuid import uuid4


def check(port: int):
    def request(method, path, expected, payload=None, key=None):
        headers = {"Content-Type": "application/json"}
        if key is not None:
            headers["Idempotency-Key"] = key
        client = HTTPConnection("127.0.0.1", port, timeout=6)
        try:
            client.request(method, path, json.dumps(payload) if payload else None, headers)
            response = client.getresponse()
            print(method, path, response.status, response.getheader("X-Cache") or "")
            if response.status != expected:
                raise RuntimeError(f"预期状态码 {expected}，实际为 {response.status}")
            return json.load(response)
        finally:
            client.close()

    if request("GET", "/health", 200) != {"status": "healthy", "database": "ok", "redis": "ok"}:
        raise RuntimeError("请先核对练习栈和端口")
    key = "demo-" + uuid4().hex
    payload = {"name": key}
    request("POST", "/agents", 422, payload)
    # 先校验编号能否写进 INTEGER 列。越界的读取不应落到数据库才报错。
    request("GET", f"/agents/{2**31}", 422)
    request("GET", f"/agents/{2**63}", 422)
    created = request("POST", "/agents", 201, payload, key)
    if created.get("name") != key or type(created.get("id")) is not int:
        raise RuntimeError("无法核实新建的练习配置，停止操作")
    path = "/agents/" + str(created["id"])
    if request("POST", "/agents", 200, payload, key) != created:
        raise RuntimeError("重试得到不同的记录")
    request("POST", "/agents", 409, {"name": key + "-changed"}, key)
    if request("GET", path, 200) != created:
        raise RuntimeError("记录内容改变，停止操作")
    if [row for row in request("GET", "/agents", 200) if row["name"] == key] != [created]:
        raise RuntimeError("列表里应当只有一条本次创建的记录")
    request("DELETE", path, 200)
    request("GET", path, 404)
    request("POST", "/agents", 410, payload, key)
    if any(row["name"] == key for row in request("GET", "/agents", 200)):
        raise RuntimeError("删除后列表仍返回旧数据")
    print("同号重试只创建一条，改名被拒，删除后旧请求没有重建记录。")


if __name__ == "__main__":
    if len(sys.argv) != 2 or not sys.argv[1].isdigit() or not 0 < int(sys.argv[1]) < 65536:
        raise SystemExit("用法：python check_http.py 本机练习端口")
    check(int(sys.argv[1]))
