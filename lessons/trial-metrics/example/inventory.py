"""被测的两版预占逻辑。只在练习创建的 SQLite 文件中写入。"""

import sqlite3
from contextlib import closing


class Inventory:
    def __init__(self, path, version):
        if version not in ("v1", "v2"):
            raise ValueError("未知版本")
        self.path = path
        self.version = version
        with closing(sqlite3.connect(path)) as db:
            db.executescript("""
                CREATE TABLE stock (sku TEXT PRIMARY KEY, available INTEGER);
                INSERT INTO stock VALUES ('pen', 10);
                CREATE TABLE reservations (request_id TEXT, sku TEXT, qty INTEGER);
            """)

    def reserve(self, request_id, sku, qty, *, fail_after_update=False):
        if not request_id or type(qty) is not int or qty <= 0:
            return {"status": "invalid"}
        with closing(sqlite3.connect(self.path, timeout=10)) as db, db:
            # 先取得写事务，再查重、扣减和记录，避免两个写者都认为自己是第一个。
            db.execute("BEGIN IMMEDIATE")
            if self.version == "v2":
                prior = db.execute(
                    "SELECT sku, qty FROM reservations WHERE request_id = ?",
                    (request_id,),
                ).fetchone()
                if prior is not None:
                    if prior != (sku, qty):
                        return {"status": "conflict"}
                    return {"status": "ok", "request_id": request_id}
            # v1 没有跨调用查重。相同编号第二次进入，仍会执行下面的写入。
            result = db.execute(
                "UPDATE stock SET available = available - ? WHERE sku = ? AND available >= ?",
                (qty, sku, qty),
            )
            if result.rowcount != 1:
                return {"status": "unavailable"}
            if fail_after_update:
                raise RuntimeError("模拟写预占记录前中断")
            db.execute(
                "INSERT INTO reservations VALUES (?, ?, ?)", (request_id, sku, qty)
            )
            return {"status": "ok", "request_id": request_id}

    def snapshot(self):
        with closing(sqlite3.connect(self.path)) as db:
            stock = db.execute(
                "SELECT available FROM stock WHERE sku='pen'"
            ).fetchone()[0]
            rows = db.execute(
                "SELECT * FROM reservations ORDER BY request_id"
            ).fetchall()
            return {"stock": stock, "records": [list(row) for row in rows]}
