"""固定订单的最小 stdio 服务。这里只实现实验用消息子集。"""

import json
import sys

VERSION = "2025-11-25"
SCHEMA = {
    "type": "object",
    "properties": {"order_id": {"type": "string"}},
    "required": ["order_id"],
    "additionalProperties": False,
}


def dispatch(method, params):
    """服务端独立校验参数，订单不存在属于业务失败。
    日志不得混入标准输出协议帧。"""
    if method == "initialize":
        return {
            "protocolVersion": VERSION,
            "serverInfo": {"name": "orders", "version": "1.0"},
            "capabilities": {"tools": {}},
        }
    if method == "tools/list":
        return {
            "tools": [
                {"name": "get_order", "description": "读取单笔订单状态", "inputSchema": SCHEMA}
            ]
        }
    if method == "tools/call":
        args = params.get("arguments", {})
        if (
            params.get("name") != "get_order"
            or not isinstance(args, dict)
            or set(args) != {"order_id"}
            or not isinstance(args["order_id"], str)
            or not args["order_id"].strip()
        ):
            raise ValueError("参数错误")
        ok = args["order_id"] == "ord_1001"
        return {
            "isError": not ok,
            "content": [{"type": "text", "text": "pending" if ok else "not_found"}],
        }
    raise LookupError("不支持的方法")


def serve():
    stage = "new"
    for raw in sys.stdin:
        obj = json.loads(raw)
        method = obj["method"]
        if "id" not in obj:
            # 通知没有对应的协议响应。
            if stage == "handshake" and method == "notifications/initialized":
                stage = "ready"
            continue
        reply = {"jsonrpc": "2.0", "id": obj["id"]}
        try:
            if method == "initialize" and stage == "new":
                stage = "handshake"
            elif stage != "ready" or method == "initialize":
                raise ValueError("顺序错误")
            reply["result"] = dispatch(method, obj.get("params", {}))
        except (ValueError, LookupError) as exc:
            reply["error"] = {
                "code": -32602 if isinstance(exc, ValueError) else -32601,
                "message": str(exc),
            }
        print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    serve()
