"""预设回复替代模型。三个文件是合成输入，所有写入都在内存内。"""

import json
from collections import Counter

SOURCES = {"route": "路由调用登录服务", "service": "服务核对密码", "session": "通过后签发会话"}
TARGET = "artifacts/login-flow.md"


def fingerprint(action):
    """对象键顺序不重要，数组顺序仍要保留。
    统计覆盖本次运行的全部历史。"""
    return json.dumps(action, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def missing(read, output, strict):
    """只看读过的文件和交付路径会放行空标题。
    严格模式逐项核对登录路由、服务和签发逻辑。"""
    gaps = [name for name in SOURCES if name not in read]
    if TARGET not in output:
        gaps.append("缺少说明文件")
    elif strict:
        for name, relation in SOURCES.items():
            if f"{name} · {relation}" not in output[TARGET].splitlines():
                gaps.append(f"缺少 {name} 的关系和来源")
    return gaps


def run(actions, limit=6, strict=True):
    """先核对预算和取消，再分派动作。
    提前给出 Final 时向下一轮提供缺项，避免把协议终止当成交付。"""
    counts = Counter()
    reads = set()
    written = {}
    trace = []

    def finish(status):
        return status, trace, written

    # 限制取出动作的次数。循环预算用完后连下一次模型决策都不发起。
    it = iter(actions)
    for turn in range(1, limit + 1):
        action = next(it, None)
        if action is None:
            return finish("INCOMPLETE")
        kind = action["op"]
        if kind == "abort":
            return finish("ABORTED")
        if kind == "final":
            if turn >= limit:
                return finish("MAX_TURNS_EXCEEDED")
            gaps = missing(reads, written, strict)
            if not gaps:
                return finish("COMPLETED")
            trace.append(("FINAL_REJECTED", gaps))
            continue
        key = fingerprint(action)
        counts[key] += 1
        if counts[key] > 2:
            return finish("REPEATED_ACTION")
        if kind == "read":
            reads.add(action["name"])
        elif kind == "write":
            written[TARGET] = action["body"]
        elif kind != "search":
            raise ValueError("未知动作")
        trace.append((kind, turn))
    return finish("MAX_TURNS_EXCEEDED")


def script(body):
    return [{"op": "read", "name": k} for k in SOURCES] + [
        {"op": "write", "body": body},
        {"op": "final"},
    ]


if __name__ == "__main__":
    for limit, strict in [(5, False), (6, False), (6, True)]:
        status, trace, _ = run(script("# 登录"), limit, strict)
        print("轮数", limit, "核对正文", strict, status, trace[-1])
