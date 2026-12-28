import argparse
import json
import sqlite3
from pathlib import Path

def check(list_orders, limit):
    db = sqlite3.connect(":memory:")
    try:
        db.executescript("""
            CREATE TABLE orders(id INTEGER PRIMARY KEY, user_id INTEGER);
            CREATE TABLE order_items(id INTEGER PRIMARY KEY, order_id INTEGER, sku TEXT);
            INSERT INTO orders VALUES (1, 10), (2, 10), (3, 20);
            INSERT INTO order_items VALUES (1, 1, 'bag'), (2, 1, 'pen'), (3, 3, 'book');
        """)
        queries = []
        db.set_trace_callback(queries.append)
        rows = list_orders(db, 10)
        count = sum(q.lstrip().upper().startswith("SELECT") for q in queries)
        ids = [row["id"] for row in rows]
        items = {row["id"]: sorted(row["items"]) for row in rows}
        checks = {
            "user_isolation": sorted(ids) == [1, 2] and all(r["user_id"] == 10 for r in rows),
            "details_complete": items.get(1) == ["bag", "pen"] and items.get(2) == [],
            "select_limit": 0 < count <= limit,
        }
        print(json.dumps({"user_id": 10, "returned_order_ids": ids,
                          "select_count": count, "max_selects": limit, "checks": checks}, indent=2))
        return all(checks.values())
    finally:
        db.close()

if __name__ == "__main__":
    import importlib.util
    cli = argparse.ArgumentParser()
    cli.add_argument("--source", type=Path, required=True)
    cli.add_argument("--max-selects", type=int, default=2)
    args = cli.parse_args()
    if args.source.resolve() != Path("app/orders.py").resolve():
        cli.error("请从已核对的订单样例根目录运行")
    spec = importlib.util.spec_from_file_location("orders", args.source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    raise SystemExit(0 if check(module.list_orders, args.max_selects) else 1)
