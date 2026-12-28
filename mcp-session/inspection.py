"""模拟应用如何关联三种消息。这里的字段是内部表示，不构成协议实现。"""

from dataclasses import dataclass, field


@dataclass
class Report:
    run: str
    call: str
    task: str
    devices: set[str] = field(default_factory=set)
    ui_closed: bool = False
    status: str = "waiting"

    def receive(self, kind, identifier, payload):
        ids = {"tool": self.call, "task": self.task, "ui": self.run}
        if kind not in ids or ids[kind] != identifier:
            raise ValueError("找不到对应关系")
        if kind == "tool":
            self.devices = set(payload["devices"])
        elif kind == "ui":
            self.ui_closed = payload["event"] == "RunFinished"
        elif payload.get("state") == "completed":
            checked = payload.get("checked", [])
            ok = (
                self.devices
                and self.devices == set(checked)
                and len(checked) == len(self.devices)
            )
            self.status = "accepted" if ok else "needs_review"
        else:
            self.status = "waiting"
        return self.status


if __name__ == "__main__":
    report = Report("U3", "C2", "T9")
    print(report.receive("tool", "C2", {"devices": ["A", "B"]}))
    print(report.receive("ui", "U3", {"event": "RunFinished"}))
    print(report.receive("task", "T9", {"state": "completed", "checked": ["A", "B"]}))
