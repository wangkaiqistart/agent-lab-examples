"""本机订单样本。标准输出只留给协议消息。"""
import argparse

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

app = MCPServer("orders")
# 金额是示例数据，单位为元。写入工具只生成一份模拟回执。
orders = {"ord_1001": ("shipped", 199), "ord_1002": ("pending", 88)}


@app.tool()
def get_order(order_id: str) -> dict[str, object]:
    """按完整订单号查看状态和金额。"""
    if order_id not in orders:
        raise ToolError("ORDER_NOT_FOUND")
    status, amount = orders[order_id]
    return dict(order_id=order_id, status=status, amount=amount)


@app.tool()
def create_ticket(order_id: str, reason: str) -> dict[str, object]:
    """对已知订单模拟售后登记，不写入业务系统。"""
    if order_id not in orders:
        raise ToolError("ORDER_NOT_FOUND")
    if len(reason.strip()) not in range(4, 101):
        raise ToolError("INVALID_REASON")
    return dict(ok=True, order_id=order_id, ticket_id="ticket_2001")


@app.resource("policy://order-status")
def status_guide() -> str:
    return "pending 表示待处理，shipped 表示已发货，cancelled 表示已取消。"


@app.prompt()
def order_assistant(order_id: str) -> str:
    return f"请用 get_order 核实 {order_id}，再对照状态说明回答。"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--http", action="store_true")
    if parser.parse_args().http:
        app.run("streamable-http", host="127.0.0.1", port=8000)
    else:
        app.run("stdio")
