"""跨会话的记忆只提供线索，实际行动前仍需按 source 打开当前依据。"""

import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory


def remember(db, project, topic, key, value, source, start, end, replaces=None):
    """同一项目内用唯一编号定位知识。
    新增时缩短旧规则的有效区间，两次写入在同一事务中完成。"""
    if not all(isinstance(x, str) and x.strip() for x in (project, topic, key, value, source)):
        raise ValueError("缺少内容或出处")
    if type(start) is not int or type(end) is not int or start >= end:
        raise ValueError("缺少出处或有效期错误")
    with db:
        db.execute("""CREATE TABLE IF NOT EXISTS notes (
            project TEXT, topic TEXT, key TEXT, value TEXT, source TEXT,
            start INTEGER, end INTEGER, PRIMARY KEY(project, key))""")
        if replaces:
            # 项目、主题与生效区间必须一致，避免更新到同名的另一条记录。
            changed = db.execute(
                """UPDATE notes SET end=?
                WHERE project=? AND topic=? AND key=? AND start<? AND end>?""",
                (start, project, topic, replaces, start, start),
            ).rowcount
            if changed != 1:
                raise ValueError("找不到可替换的现行记录")
        db.execute(
            "INSERT INTO notes VALUES (?,?,?,?,?,?,?)",
            (project, topic, key, value, source, start, end),
        )


def recall(db, project, topic, day):
    """先限定项目、主题和有效区间，再看现行记录是否相互矛盾。
    到期日当天不能继续沿用旧值。"""
    if type(day) is not int:
        raise ValueError("查询日期必须是整数日")
    rows = db.execute(
        """SELECT value, source FROM notes
        WHERE project=? AND topic=? AND start<=? AND end>? ORDER BY key""",
        (project, topic, day, day),
    ).fetchall()
    if not rows:
        return "missing", []
    # 有效资料互相矛盾时，把出处一并交回。时间较新本身不赋予更高可信度。
    return ("conflict" if len({r[0] for r in rows}) > 1 else "found"), rows


def sample(db):
    remember(db, "warehouse", "ttl", "old", "30 分钟", "policy-old.md", 1, 100)
    remember(db, "warehouse", "ttl", "new", "60 分钟", "policy-new.md", 30, 100, "old")
    remember(db, "billing", "ttl", "new", "5 分钟", "checkout.md", 1, 100)


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        file = Path(folder) / "knowledge.db"
        db = sqlite3.connect(file)
        sample(db)
        db.close()
        reader = sqlite3.connect(file)
        try:
            for day in [29, 30, 100]:
                print(day, recall(reader, "warehouse", "ttl", day))
        finally:
            reader.close()
