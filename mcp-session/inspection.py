"""模拟应用如何关联三种消息。这里的字段是内部表示，不构成协议实现。"""

from dataclasses import dataclass, field


def device_set(items):
    """只接受非空、不重复的设备编号列表。字符串和字典也可迭代，不能直接转集合。"""
    if not isinstance(items, list) or not items:
        return set()
    if any(not isinstance(item, str) or not item.strip() for item in items):
        return set()
    keys = set(items)
    return keys if len(keys) == len(items) else set()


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
        data = payload if isinstance(payload, dict) else {}
        if kind == "tool":
            devices = device_set(data.get("devices"))
            # 设备清单变化后，上一份验收结果不能沿用。
            if not devices or (self.devices and devices != self.devices):
                self.status = "needs_review"
            self.devices = devices
        elif kind == "ui":
            self.ui_closed = data.get("event") == "RunFinished"
        elif data.get("state") == "completed":
            checked = device_set(data.get("checked"))
            ok = bool(self.devices) and self.devices == checked
            self.status = "accepted" if ok else "needs_review"
        else:
            self.status = "waiting"
        return self.status


if __name__ == "__main__":
    report = Report("U3", "C2", "T9")
    print(report.receive("tool", "C2", {"devices": ["A", "B"]}))
    print(report.receive("ui", "U3", {"event": "RunFinished"}))
    print(report.receive("task", "T9", {"state": "completed", "checked": ["A", "B"]}))
