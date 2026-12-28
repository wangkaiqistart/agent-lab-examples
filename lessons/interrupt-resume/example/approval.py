"""双审和修订实验。审批决定是固定输入，预发仅增加计数。"""

from typing import TypedDict
from langgraph.graph import END, START, StateGraph
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command, interrupt


class Ticket(TypedDict):
    version: str
    revision: int
    history: list[dict]
    status: str
    deployments: int


def collect(role):
    def review(state):
        pending = dict(role=role, version=state["version"], revision=state["revision"])
        answer = interrupt(pending)
        return {"history": [*state["history"], answer]}
    return review


def decide(state):
    # 旧票保留供审计，本次只认当前版本和当前轮次。
    current = [v for v in state["history"]
               if v["version"] == state["version"] and v["revision"] == state["revision"]]
    if len(current) != 2 or {v["role"] for v in current} != {"lead", "security"}:
        return {"status": "invalid"}
    actions = {v["action"] for v in current}
    if "reject" in actions:
        return {"status": "rejected"}
    if actions == {"approve"}:
        return {"status": "approved"}
    if "revise" in actions and actions <= {"approve", "revise"}:
        if state["revision"] == 0:
            return {"revision": 1, "status": "review"}
        return {"status": "incomplete"}
    return {"status": "invalid"}


def compile_graph(store):
    g = StateGraph(Ticket)
    g.add_node("lead", collect("lead"))
    g.add_node("security", collect("security"))
    g.add_node("decide", decide)
    g.add_node("stage", lambda s: {"deployments": s["deployments"] + 1,
                                  "status": "await_canary"})
    g.add_edge(START, "lead")
    g.add_edge("lead", "security")
    g.add_edge("security", "decide")
    g.add_conditional_edges("decide", lambda s: s["status"], {
        "approved": "stage", "review": "lead", "rejected": END,
        "incomplete": END, "invalid": END,
    })
    g.add_edge("stage", END)
    return g.compile(checkpointer=store)


def step(db, ticket, answer=None):
    if not isinstance(ticket, str) or not ticket.strip():
        raise ValueError("缺工单号")
    cfg = {"configurable": {"thread_id": ticket}}
    with SqliteSaver.from_conn_string(str(db)) as store:
        app = compile_graph(store)
        old = app.get_state(cfg)
        if answer is None:
            if old.values:
                raise ValueError("已有工单")
            request = Ticket(version="v2", revision=0, history=[],
                             status="review", deployments=0)
        else:
            paused = [i for task in old.tasks for i in task.interrupts]
            if len(old.next) != 1 or len(paused) != 1 or not isinstance(answer, dict):
                raise ValueError("没有对应待批工单")
            if (answer.get("ticket") != ticket or answer.get("role") != old.next[0]
                    or answer.get("version") != old.values["version"]
                    or type(answer.get("revision")) is not int
                    or answer["revision"] != old.values["revision"]
                    or answer.get("action") not in ("approve", "reject", "revise")):
                raise ValueError("审批与工单不符")
            request = Command(resume=answer)
        events = [key for event in app.stream(request, cfg, stream_mode="updates")
                  for key in event]
        now = app.get_state(cfg)
        return now.values, now.next, events
