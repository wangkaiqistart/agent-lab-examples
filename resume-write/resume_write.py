"""模拟发布说明。单执行者，存档与业务记录分开提交。"""

from contextlib import closing
from pathlib import Path
from sqlite3 import connect
from tempfile import TemporaryDirectory


def valid_steps(n):
    return type(n) is int and 0 <= n < 2**53


def prepare(db, job, text, limit):
    """第一次启动时确定目标和总预算。恢复时读原值。"""
    if not all(isinstance(s, str) and s.strip() for s in (job, text)) or not valid_steps(limit):
        raise ValueError("任务、正文或预算无效")
    with db:
        db.execute("""CREATE TABLE IF NOT EXISTS tasks(
            job TEXT PRIMARY KEY, body TEXT, phase TEXT, left_steps INTEGER)""")
        db.execute("""CREATE TABLE IF NOT EXISTS posted(
            job TEXT PRIMARY KEY, body TEXT)""")
        db.execute("INSERT OR IGNORE INTO tasks VALUES (?, ?, 'new', ?)", (job, text, limit))
    saved, phase, left = db.execute(
        "SELECT body, phase, left_steps FROM tasks WHERE job=?", (job,)
    ).fetchone()
    # SQLite 的列类型不能保证历史记录里的余额仍然是合法整数。
    if phase not in ("new", "uncertain", "done") or not valid_steps(left):
        raise ValueError("存档状态或剩余预算无效")
    if saved != text:
        raise ValueError("任务内容已变，请重新确认")
    return phase, left


def checkpoint(db, job, phase, left):
    with db:
        db.execute("UPDATE tasks SET phase=?, left_steps=? WHERE job=?", (phase, left, job))


def publish(db, job, text):
    # 本地业务表模拟另一项服务。故意与存档分两次提交。
    with db:
        db.execute("INSERT INTO posted VALUES (?, ?)", (job, text))


def run(db, job, text, limit=2, *, cut=None, send=publish):
    """cut 用于模拟进程中断。send 参数让测试可以统计实际调用次数。"""
    phase, left = prepare(db, job, text, limit)
    if phase == "done":
        return "already_done"
    if phase == "new":
        if left == 0:
            return "budget_exhausted"
        left -= 1
        checkpoint(db, job, "uncertain", left)
        if cut == "before_send":
            return "interrupted"
        send(db, job, text)
        if cut == "after_send":
            return "interrupted"
    elif phase != "uncertain":
        raise ValueError("无法识别存档状态")

    # 无论是否从断点恢复，都用同一笔业务记录验收。不存在也不自动重发。
    if left == 0:
        return "budget_exhausted"
    checkpoint(db, job, "uncertain", left - 1)
    receipt = db.execute("SELECT body FROM posted WHERE job=?", (job,)).fetchone()
    if receipt != (text,):
        return "needs_review"
    checkpoint(db, job, "done", left - 1)
    return "completed"


def demo():
    with TemporaryDirectory() as folder:
        path = Path(folder) / "demo.db"
        for cut in ("after_send", None, None):
            with closing(connect(path)) as db:
                result = run(db, "R7", "到期时结束登录会话", cut=cut)
                rows = db.execute("SELECT COUNT(*) FROM posted").fetchone()[0]
                print(result, "发布记录", rows)
        with closing(connect(path)) as db:
            run(db, "R8", "增加边界测试", cut="before_send")
            print("没有回执", run(db, "R8", "增加边界测试"))


if __name__ == "__main__":
    demo()
