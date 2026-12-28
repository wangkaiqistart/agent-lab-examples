"""只启动同目录已知的教学服务。模型参数从来不参与进程创建。"""

import json
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

from server import SCHEMA, VERSION


class Host:
    def __init__(self, process):
        self.process = process
        self.seq = 0
        self.tools = {}
        self.calls = 0

    def request(self, method, params, notify=False):
        message = {"jsonrpc": "2.0", "method": method, "params": params}
        if not notify:
            self.seq += 1
            message["id"] = self.seq
        self.process.stdin.write(json.dumps(message) + "\n")
        self.process.stdin.flush()
        if notify:
            return
        line = self.process.stdout.readline()
        if not line:
            raise ConnectionError("服务连接已断开")
        response = json.loads(line)
        if (
            not isinstance(response, dict)
            or response.get("jsonrpc") != "2.0"
            or type(response.get("id")) is not int
            or response["id"] != self.seq
            or "error" in response
            or not isinstance(response.get("result"), dict)
        ):
            raise ValueError("协议响应异常")
        return response["result"]

    def discover_tools(self):
        """宿主先完成握手，核对服务声明，再用限定名指向允许的动作。
        同名映射冲突会被拒绝。"""
        hello = self.request(
            "initialize",
            {
                "protocolVersion": VERSION,
                "clientInfo": {"name": "host", "version": "1.0"},
                "capabilities": {},
            },
        )
        if hello["protocolVersion"] != VERSION or "tools" not in hello["capabilities"]:
            raise ValueError("能力不兼容")
        self.request("notifications/initialized", {}, notify=True)
        for item in self.request("tools/list", {})["tools"]:
            name = item["name"]
            if name != "get_order" or item["inputSchema"] != SCHEMA:
                continue
            alias = "orders_" + name
            if alias in self.tools:
                raise ValueError("名称冲突")
            self.tools[alias] = name

    def invoke(self, call_id, name, args):
        """本地拒绝不产生远程尝试，业务失败必须已经收到服务返回。
        消息 ID 由宿主写入。"""

        def result(text):
            return {"role": "tool", "tool_call_id": call_id, "content": text}

        if name not in self.tools:
            return result("TOOL_NOT_FOUND")
        if (
            not isinstance(args, dict)
            or set(args) != {"order_id"}
            or not isinstance(args["order_id"], str)
            or not args["order_id"].strip()
        ):
            return result("INVALID_ARGUMENT")
        self.calls += 1
        response = self.request("tools/call", {"name": self.tools[name], "arguments": args})
        if type(response.get("isError", False)) is not bool:
            return result("INVALID_OUTPUT")
        if response.get("isError"):
            return result("MCP_TOOL_ERROR")
        parts = response.get("content", [])
        if (
            not isinstance(parts, list)
            or len(parts) != 1
            or not isinstance(parts[0], dict)
            or parts[0].get("type") != "text"
            or parts[0].get("text") not in ("pending", "paid")
        ):
            return result("INVALID_OUTPUT")
        return result(parts[0]["text"])


@contextmanager
def session():
    path = Path(__file__).with_name("server.py")
    with subprocess.Popen(
        [sys.executable, "-I", str(path)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    ) as process:
        host = Host(process)
        try:
            host.discover_tools()
            yield host
        finally:
            process.stdin.close()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


if __name__ == "__main__":
    with session() as host:
        for i, params in enumerate([{"order_id": "ord_1001"}, {}, {"order_id": "missing"}]):
            before = host.calls
            msg = host.invoke(f"c{i}", "orders_get_order", params)
            print(msg["tool_call_id"], msg["content"], "服务调用", host.calls - before)
