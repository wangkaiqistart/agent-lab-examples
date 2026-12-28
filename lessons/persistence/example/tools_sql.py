import sqlite3
from contextlib import closing

items = [
    ("find", "查订单", "search"), ("scan", "检索文档", "search"),
    ("save", "存草稿", "write"), ("ask", "补问信息", "review"),
    ("clock", "查时间", "read"),
]
with closing(sqlite3.connect(":memory:")) as db:
    with db:
        db.execute("""CREATE TABLE tools(
            id INTEGER PRIMARY KEY, name TEXT UNIQUE, description TEXT, category TEXT
        )""")
        db.executemany("INSERT INTO tools(name,description,category) VALUES (?,?,?)", items)
    found = db.execute("SELECT name FROM tools WHERE category=? ORDER BY id", ("search",))
    assert found.fetchall() == [("find",), ("scan",)]
    with db:
        db.execute("UPDATE tools SET description=? WHERE name=?", ("查询运单", "find"))
        db.execute("DELETE FROM tools WHERE name=?", ("clock",))
    print(db.execute("SELECT category,count(*) FROM tools GROUP BY category ORDER BY category").fetchall())
