"""只用于本机启动的独立实验栈，新增一份虚构草稿，核对缓存与条件更新。"""

import json
from http.client import HTTPConnection


def request(method, path, body=None, *, expected=200, source=None):
    connection = HTTPConnection("127.0.0.1", 8766, timeout=5)
    try:
        data = json.dumps(body).encode() if body is not None else None
        connection.request(method, path, data, {"Content-Type": "application/json"})
        response = connection.getresponse()
        observed = response.getheader("X-Source")
        print(method, response.status, observed or "")
        if response.status != expected or (source and observed != source):
            raise RuntimeError("状态码或读取来源不符")
        return json.load(response)
    finally:
        connection.close()


def check():
    # 只操作当前请求新建的虚构草稿，不接收外部地址或已有业务编号。
    if request("GET", "/health/ready") != {"ready": True}:
        raise RuntimeError("服务未就绪")
    path = "/drafts/" + request("POST", "/drafts", {"body": "周五"}, expected=201)["id"]
    for source in ("database", "cache"):
        if request("GET", path, source=source) != {"body": "周五", "revision": 1}:
            raise RuntimeError("首次读回不符")
    updated = request("PUT", path, {"body": "周六", "revision": 1})
    if updated["revision"] != 2:
        raise RuntimeError("更新响应中缺少新版次")
    request("PUT", path, {"body": "周日", "revision": 1}, expected=409)
    if request("GET", path, source="database") != {"body": "周六", "revision": 2}:
        raise RuntimeError("旧版覆盖了新版")
    print("版本冲突已被拒绝，重新读取确认周六 v2。")
    return path


if __name__ == "__main__":
    check()
