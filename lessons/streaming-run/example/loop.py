"""一次 Run 只有一个写者。取消和超时都要结束上游，再交付已有片段。"""

import asyncio
from contextlib import aclosing
from time import monotonic

from model_adapter import normalize, sample


def start(run, prompt, provider=sample):
    if run.worker is not None:
        raise ValueError("已经创建生成任务")
    run.worker = asyncio.create_task(generate(run, prompt, provider))

    def on_exit(task):
        # 创建后立即取消，协程可能还没进入 try 块。
        if task.cancelled() and not run.closed:
            run.emit("run.cancelled", partial_text="")

    run.worker.add_done_callback(on_exit)


async def generate(run, prompt, provider):
    text = ""
    usage = reason = None
    try:
        # 只给首个业务事件前的超时一次重试机会。
        for attempt in range(2):
            run.attempts += 1
            try:
                async with aclosing(provider(prompt)) as upstream:
                    async for chunk in upstream:
                        if run.status == "cancelling":
                            raise asyncio.CancelledError
                        # 结束原因是这一条回答的边界。不能用第二个 stop 把截断改成成功。
                        if reason is not None and (
                            chunk.get("choices") or chunk.get("usage") is None
                        ):
                            raise ValueError("结束后只接受用量")
                        for kind, value in normalize(chunk):
                            if kind == "text.delta":
                                timing = {}
                                if not text:
                                    timing["ttft_ms"] = round(
                                        (monotonic() - run.started) * 1000
                                    )
                                run.emit(kind, delta=value, **timing)
                                text += value
                            elif kind == "model.finished":
                                reason = value
                            elif kind == "model.usage":
                                if usage is not None:
                                    raise ValueError("重复的用量")
                                usage = value
                break
            except TimeoutError:
                if text or reason or usage is not None or attempt:
                    raise
                await asyncio.sleep(0.01)
        if run.status == "cancelling":
            raise asyncio.CancelledError
        if reason == "stop" and not text.strip():
            reason = "empty_reply"
        if reason == "stop":
            run.emit("run.completed", text=text, usage=usage)
        else:
            run.emit("run.failed", reason=reason or "incomplete", partial_text=text)
    except asyncio.CancelledError:
        run.emit("run.cancelled", partial_text=text)
        raise
    # 运行边界要把任意适配器故障转换成唯一终态，不向客户端暴露异常正文。
    except Exception as exc:  # noqa: BLE001
        run.emit("run.failed", reason=type(exc).__name__, partial_text=text)
