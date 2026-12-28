"""本地双人审批实验。记录所有意见，但拒绝拥有否决权。"""

from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

REQUIRED = {"build", "unit", "scan", "dependencies"}


class ReleaseState(TypedDict):
    version: str
    checks: list[tuple[str, bool]]
    votes: dict[str, bool]
    deployments: int
    status: str


def collect_checks(state):
    """固定四个检查名，缺项、重复、失败都不能进入审批。
    通过只意味着可以转交人工。"""
    rows = state["checks"]
    # 单独使用 all 会放过空列表、缺项和重复。先比较集合再检查数量。
    valid = (
        {k for k, v in rows} == REQUIRED
        and len(rows) == len(REQUIRED)
        and all(v is True for k, v in rows)
    )
    return {"status": "ready" if valid else "invalid"}


def approval(role):
    """由 interrupt 返回占位请求。
    恢复时重新执行这个节点，所以写动作放在独立节点中。"""

    def node(state):
        version = state["version"]
        vote = interrupt({"role": role, "version": version})
        if (
            vote["role"] != role
            or vote["version"] != version
            or type(vote["allow"]) is not bool
        ):
            raise ValueError("决定和暂停点不匹配")
        return {"votes": {**state["votes"], role: vote["allow"]}}

    return node


def route_approval(state):
    """先核对角色、版本和决策类型。
    程序记录两次意见供审计，任何一次拒绝都防止进入预发。"""
    votes = state["votes"]
    return "stage" if all(votes.get(r) is True for r in ("lead", "security")) else "reject"


def stage(state):
    # 只增加演示计数。真实发布还要用业务键核对回执。
    return {"deployments": state["deployments"] + 1, "status": "await_canary"}


def graph(store):
    g = StateGraph(ReleaseState)
    g.add_node("checks_gate", collect_checks)
    g.add_node("lead", approval("lead"))
    g.add_node("security", approval("security"))
    g.add_node("stage", stage)
    g.add_node("reject", lambda state: {"status": "rejected"})
    g.add_edge(START, "checks_gate")
    g.add_conditional_edges(
        "checks_gate", lambda s: "lead" if s["status"] == "ready" else END, ["lead", END]
    )
    g.add_edge("lead", "security")
    g.add_conditional_edges("security", route_approval, ["stage", "reject"])
    g.add_edge("stage", END)
    g.add_edge("reject", END)
    return g.compile(checkpointer=store)


def advance(db, ticket, *, vote=None, checks=None):
    """每次调用重建图，打开相同的 SQLite 文件。
    恢复前检查下一节点，避免把旧决定交给另一个角色。"""
    config = {"configurable": {"thread_id": ticket}}
    with SqliteSaver.from_conn_string(str(db)) as store:
        app = graph(store)
        before = app.get_state(config)
        if vote is None:
            if before.values:
                raise ValueError("重复受理")
            request = {
                "version": "v2",
                "checks": checks
                if checks is not None
                else [(k, True) for k in sorted(REQUIRED)],
                "votes": {},
                "deployments": 0,
                "status": "new",
            }
        else:
            # 校验在恢复之前完成，错误的回执不会被写入 checkpoint。
            if (
                not isinstance(vote, dict)
                or before.next != (vote.get("role"),)
                or before.values["version"] != vote.get("version")
                or type(vote.get("allow")) is not bool
            ):
                raise ValueError("过期或错位的审批")
            request = Command(resume=vote)
        app.invoke(request, config)
        state = app.get_state(config)
        return state.values, state.next


def decision(role, allow):
    return {"version": "v2", "role": role, "allow": allow}


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        db = Path(folder) / "state.sqlite"
        for first, last in product((True, False), repeat=2):
            ticket = f"ticket-{first}-{last}"
            advance(db, ticket)
            advance(db, ticket, vote=decision("lead", first))
            state, _ = advance(db, ticket, vote=decision("security", last))
            print(
                first,
                last,
                "仅末票",
                last,
                "整体",
                state["status"],
                "预发",
                state["deployments"],
            )
