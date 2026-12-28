import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE chats(tenant TEXT, id TEXT, body TEXT, PRIMARY KEY(tenant, id))")
cache = {}

def get(key):
    if key not in cache:
        row = db.execute("SELECT body FROM chats WHERE tenant=? AND id=?", key).fetchone()
        if not row:
            return None
        cache[key] = row[0]
    return cache[key]

def write(key, body, *, create=False):
    with db:
        if create:
            db.execute("INSERT INTO chats VALUES(?,?,?)", (*key, body))
        elif body is None:
            db.execute("DELETE FROM chats WHERE tenant=? AND id=?", key)
        else:
            db.execute("UPDATE chats SET body=? WHERE tenant=? AND id=?", (body, *key))
    cache.pop(key, None)

key = ("A", "c1")
write(key, "第一版", create=True)
assert get(key) == "第一版" and get(("B", "c1")) is None
try:
    write(key, "重复", create=True)
except sqlite3.IntegrityError:
    assert get(key) == "第一版"
else:
    raise AssertionError("主键约束没有生效")
write(key, "第二版")
assert get(key) == "第二版"
write(key, None)
assert get(key) is None and key not in cache
db.close()
print("重复写入已回滚｜更新后读到第二版｜删除后无缓存")
