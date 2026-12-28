"""只分析指定任务已采集的事件，不执行文件里的指令。"""

from pathlib import Path

TARGET = "order-list-review/SKILL.md"
CHECKS = {"owner", "empty_lines", "queries"}


def catalog():
    """读取受控样本的元数据，只把名称和用途送入目录，保留全文用于后续复核。"""
    raw = (
        Path(__file__)
        .with_name("order-list-review")
        .joinpath("SKILL.md")
        .read_text(encoding="utf-8")
    )
    # 本例只处理自带的两行元数据。通用解析器需要支持完整的 YAML 语法。
    _, header, body = raw.split("---", 2)
    fields = dict(row.split(": ", 1) for row in header.strip().splitlines())
    return fields, body.strip()


def covers(items):
    # 这里只核对覆盖范围。某项查了两次，仍然不能代替另一项。
    return isinstance(items, list) and all(isinstance(v, str) for v in items) and set(items) == CHECKS


def evaluate(task, events):
    """要求有序的选择、成功加载、实际行动和完整报告。
    读取了相同文件名也必须核对目录与内容。"""
    meta, body = catalog()
    phase = "missing"
    for event in events:
        if event.get("task") != task or event.get("ok") is not True:
            continue
        action = event.get("action")
        if phase == "missing" and action == "select" and event.get("name") == meta["name"]:
            phase = "selected"
        elif phase == "selected" and action in ("read", "expand"):
            # 显式展开和工具读取均须提供相同的正文。只看文件名会把别的技能也算上。
            if event.get("path") == TARGET and event.get("body") == body:
                phase = "loaded"
        elif phase == "loaded" and action == "check" and covers(event.get("observations")):
            phase = "executed"
        elif phase == "executed" and action == "report" and covers(event.get("items")):
            phase = "reported"
    return phase


def sample():
    meta, body = catalog()
    common = dict(task="review", ok=True)
    return [
        dict(common, action="select", name=meta["name"]),
        dict(common, action="read", path=TARGET, body=body),
        dict(common, action="check", observations=sorted(CHECKS)),
        dict(common, action="report", items=sorted(CHECKS)),
    ]


if __name__ == "__main__":
    events = sample()
    for n in range(5):
        print(n, evaluate("review", events[:n]))
    events[1]["ok"] = False
    print("读取失败", evaluate("review", events))
