"""TMS 离线练习。确认的是送交人工复核，队列里没有入账动作。"""

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from observations import review, sample


@dataclass(frozen=True)
class ReviewTask:
    """由宿主在每次调用前重新核对，不能从模型输出构造。"""

    tenant: str
    waybill: str
    operator: str
    can_read: bool = False
    can_submit: bool = False


@dataclass(frozen=True)
class Ticket:
    tenant: str
    waybill: str
    operator: str
    revision: str
    quantity: int


def enqueue(path, ticket):
    # 同一版本的回单只交接一次。数据库唯一键负责处理两个调用同时到达的情况。
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(
            """CREATE TABLE IF NOT EXISTS queue (
                tenant TEXT, waybill TEXT, revision TEXT, quantity INTEGER, operator TEXT,
                PRIMARY KEY(tenant, waybill, revision))"""
        )
        key = (ticket.tenant, ticket.waybill, ticket.revision)
        cursor = db.execute(
            "INSERT INTO queue VALUES (?,?,?,?,?) ON CONFLICT(tenant,waybill,revision) DO NOTHING",
            (*key, ticket.quantity, ticket.operator),
        )
        if cursor.rowcount == 1:
            return "queued", ticket
        stored = db.execute(
            "SELECT quantity, operator FROM queue WHERE tenant=? AND waybill=? AND revision=?",
            key,
        ).fetchone()
        if stored != (ticket.quantity, ticket.operator):
            return "conflict", None
        return "already_queued", ticket


def inspect_receipt(task, action, read, queue, *, confirmed=None):
    """先查询，再由宿主携带人工确认过的候选重入。两次都读当前版本。"""
    ids = (task.tenant, task.waybill, task.operator)
    if not all(isinstance(value, str) and value.strip() for value in ids):
        return "denied", None
    if task.can_read is not True or action != {
        "tool": "check_receipt",
        "waybill": task.waybill,
    }:
        return "denied", None
    if confirmed is not None and task.can_submit is not True:
        return "denied", None

    try:
        reply = read(task.tenant, task.waybill)
    except TimeoutError:
        return "unknown", None
    if not isinstance(reply, (tuple, list)) or len(reply) != 2:
        return "invalid_evidence", None
    revision, rows = reply
    if not isinstance(revision, str) or not revision.strip() or not isinstance(rows, list):
        return "invalid_evidence", None
    # 在按字段聚合前检查整批数据，别把别的运单或别的计量单位混进来。
    for row in rows:
        if not isinstance(row, dict) or (
            row.get("tenant"),
            row.get("waybill"),
            row.get("unit"),
        ) != (task.tenant, task.waybill, "箱"):
            return "invalid_evidence", None

    status, quantity = review(rows)
    if quantity is None:
        return status, None
    if quantity > 2**63 - 1:  # 队列的 SQLite INTEGER 只能保存有符号 64 位整数。
        return "invalid_evidence", None
    ticket = Ticket(*ids, revision, quantity)
    if confirmed is None:
        return status, ticket
    if (
        not isinstance(confirmed, Ticket)
        or type(confirmed.quantity) is not int
        or confirmed != ticket
    ):
        return "stale", None
    return enqueue(queue, ticket)


def demo():
    """预设工具提议和人工动作，重试时重新连接临时数据库。"""
    action = {"tool": "check_receipt", "waybill": "W1"}
    task = ReviewTask("T1", "W1", "alice", can_read=True, can_submit=True)
    records = [dict(row, tenant="T1", waybill="W1", unit="箱") for row in sample()]

    def read(tenant, waybill):
        assert (tenant, waybill) == ("T1", "W1")
        return revision, records

    with TemporaryDirectory() as folder:
        path = Path(folder) / "review.sqlite"
        revision = "v1"
        first, empty = inspect_receipt(task, action, read, path)
        assert empty is None and not path.exists()
        # 第二版补拍了完整表头。预设标注变化，不代表程序完成了图片识别。
        revision = "v2"
        records[0]["field"] = "received"
        _, proposal = inspect_receipt(task, action, read, path)
        sent, _ = inspect_receipt(task, action, read, path, confirmed=proposal)
        retry, _ = inspect_receipt(task, action, read, path, confirmed=proposal)
        with closing(sqlite3.connect(path)) as db:
            (count,) = db.execute("SELECT count(*) FROM queue").fetchone()
        print(
            f"初查 {first}，补证 {proposal.quantity} 箱，交接 {sent}，重试 {retry}，复核单 {count} 条"
        )


if __name__ == "__main__":
    demo()
