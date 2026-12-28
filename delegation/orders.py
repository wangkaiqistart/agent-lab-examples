"""两份只读任务共用的订单样本。输入由测试提供，输出按编号稳定排序。"""

import sqlite3
from contextlib import closing


def fixture(count):
    """总有另一位用户的订单，首单的明细刻意留空。
    只有非空断言无法核对这两项事实。"""
    # 样本给用户 10 预留 100～199，编号 200 属于另一位用户。
    if type(count) is not int or not 0 <= count <= 100:
        raise ValueError("示例支持 0 到 100 张订单")
    db = sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE orders(id INTEGER PRIMARY KEY, owner INTEGER);
        CREATE TABLE lines(order_id INTEGER, item TEXT);
        INSERT INTO orders VALUES (200,20);
        INSERT INTO lines VALUES (200,'其他用户的书');
    """)
    for i in range(count):
        db.execute("INSERT INTO orders VALUES (?,10)", (100 + i,))
        if i:
            db.executemany("INSERT INTO lines VALUES (?,?)", [(100 + i, "a"), (100 + i, "b")])
    return db


def list_orders(db, owner, *, batched):
    """查询和联表都以当前用户的订单为起点。
    左连接产生的空值不能变成一份假明细。"""
    result = {}
    if batched:
        statement = """SELECT o.id,l.item FROM orders o
            LEFT JOIN lines l ON l.order_id=o.id WHERE o.owner=? ORDER BY o.id,l.item"""
        for order_id, item in db.execute(statement, (owner,)):
            result.setdefault(order_id, [])
            if item is not None:
                result[order_id].append(item)
    else:
        # 基线保留逐行查询，方便在执行记录中看见 N+1。
        for (order_id,) in db.execute(
            "SELECT id FROM orders WHERE owner=? ORDER BY id", (owner,)
        ):
            rows = db.execute(
                "SELECT item FROM lines WHERE order_id=? ORDER BY item", (order_id,)
            )
            result[order_id] = [item for (item,) in rows]
    return result


def measure(db, batched):
    """让 SQLite 自己记录 SELECT 语句。
    对比结果内容相同、成本不同的两条路径。"""
    statements = []
    db.set_trace_callback(statements.append)
    try:
        rows = list_orders(db, 10, batched=batched)
    finally:
        # 计数范围限定在这一次检查。实际日志不宜保存带业务值的完整语句。
        db.set_trace_callback(None)
    return rows, sum(s.lstrip().upper().startswith("SELECT") for s in statements)


def overlap(a, b):
    """从较晚的开始时间算到较早的结束时间。
    两个任务首尾相接时重叠为零。"""
    if a[0] > a[1] or b[0] > b[1]:
        raise ValueError("结束早于开始")
    return max(0, min(a[1], b[1]) - max(a[0], b[0]))


if __name__ == "__main__":
    for n in [3, 6]:
        with closing(fixture(n)) as db:
            old, before = measure(db, False)
            new, after = measure(db, True)
            print(
                n,
                "单，查询",
                before,
                "→",
                after,
                "内容相等",
                old == new,
                "混入其他订单",
                200 in new,
            )
    print("重叠", overlap((2, 10), (3, 9)), "秒")
