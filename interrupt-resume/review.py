"""一次中断一次重开 SQLite，使用同一张工单关联三次执行。"""

from pathlib import Path
from tempfile import TemporaryDirectory

from release_graph import advance, decision


def review(db):
    ticket = "release"
    _, pending = advance(db, ticket)
    assert pending == ("lead",)
    _, pending = advance(db, ticket, vote=decision("lead", False))
    assert pending == ("security",)
    state, _ = advance(db, ticket, vote=decision("security", True))
    return state["status"]


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        print(review(Path(folder) / "state.db"))
