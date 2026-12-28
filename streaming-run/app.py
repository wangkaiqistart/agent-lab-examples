"""一个写者，多个读者。任务执行和读取历史没有互相调用的路径。"""

from copy import deepcopy
from dataclasses import dataclass, field


@dataclass
class RunState:
    events: list[dict] = field(default_factory=list)
    closed: bool = False
    cancelled: bool = False

    def append(self, kind, **data):
        """序号从零开始，在写入时确定。
        每个任务只有一个终态，不能在关闭后追加文本。"""
        if self.closed:
            raise ValueError("终态后不再写入")
        self.events.append(dict(seq=len(self.events), kind=kind, data=data))
        self.closed = kind in {"run.completed", "run.cancelled", "run.failed"}

    def subscribe(self, last=-1):
        """这里只读取已有记录。生产订阅还需要等待新事件、背压和过期管理。"""
        if type(last) is not int or not -1 <= last < len(self.events):
            raise ValueError("游标不在日志中")
        return deepcopy(self.events[last + 1 :])

    def cancel_run(self):
        if self.closed:
            return "finished"
        self.cancelled = True
        return "cancelling"


def open_stream_with_retry(factory, attempts=3):
    """首次可观察输出之前才允许重新建立流。此处只模拟可重试的超时。"""
    sent = False
    for index in range(attempts):
        try:
            for chunk in factory():
                sent = True
                yield chunk
            return
        except TimeoutError:
            if sent or index + 1 == attempts:
                raise


def execute_run(run, source):
    """先写进度事件，再消费上游。
    见到结束原因后继续读取用量。
    错误终态保留已经送出的部分文字。"""
    if run.events:
        raise ValueError("同一任务不能重新启动")
    text = ""
    reply = TextReply()
    run.append("run.started")
    try:
        for event in open_stream_with_retry(source):
            if run.cancelled:
                run.append("run.cancelled", partial_text=text)
                return
            delta = reply.accept(event)
            if "progress" in event:
                run.append("run.progress", completed=event["progress"])
            if delta:
                text += delta
                run.append("text.delta", text=delta)
    except ValueError:
        run.append("run.failed", reason="invalid_chunk", partial_text=text)
        return
    except TimeoutError:
        run.append("run.failed", reason="timeout", partial_text=text)
        return
    if run.cancelled:
        run.append("run.cancelled", partial_text=text)
    elif failure := reply.failure(text):
        run.append("run.failed", reason=failure, partial_text=text)
    else:
        run.append("run.completed", text=text, usage=reply.usage)


@dataclass
class TextReply:
    """内存回放和 HTTP 共用同一条规则。正文结束后最多再收一份用量。"""

    reason: str | None = None
    usage: dict | None = None

    def accept(self, part):
        if not isinstance(part, dict):
            raise ValueError("分片必须是对象")
        if self.reason is not None and (set(part) != {"usage"} or part.get("usage") is None):
            raise ValueError("正文已经结束")
        if (
            part.get("refusal")
            or part.get("tool_calls")
            or part.get("function_call") is not None
        ):
            raise ValueError("只接受文本回复")
        delta = part.get("text")
        if delta is not None and not isinstance(delta, str):
            raise ValueError("文本类型错误")
        if (reason := part.get("finish_reason")) is not None:
            if not isinstance(reason, str) or not reason:
                raise ValueError("结束原因无效")
            self.reason = reason
        if (usage := part.get("usage")) is not None:
            if self.usage is not None or not isinstance(usage, dict):
                raise ValueError("重复或无效的用量")
            self.usage = usage
        return delta

    def failure(self, text):
        if self.reason != "stop":
            return self.reason or "incomplete"
        return None if text.strip() else "empty_reply"


def sample():
    # 固定进度使两个文本增量落在游标 17 和 18，便于用纸笔验算。
    for completed in range(1, 17):
        yield {"progress": completed}
    yield {"text": "除数"}
    yield {"text": "为零时会抛出异常。", "finish_reason": "stop"}
    yield {"usage": {"total_tokens": 12}}


if __name__ == "__main__":
    state = RunState()
    calls = []

    def stream():
        calls.append("model")
        return sample()

    execute_run(state, stream)
    print("各次订阅", *[len(state.subscribe(last)) for last in (-1, 17, -1)])
    print("上游调用", len(calls), "用量", state.events[-1]["data"]["usage"])
    print(
        "增量拼接",
        "".join(e["data"]["text"] for e in state.events if e["kind"] == "text.delta"),
    )
