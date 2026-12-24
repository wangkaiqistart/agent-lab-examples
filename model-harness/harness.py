"""一次有边界的代码审查。模型只产生建议，控制流归程序。"""

from collections.abc import Callable
from dataclasses import dataclass
from time import monotonic, sleep
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


@dataclass(frozen=True)
class ContextBudget:
    window: int
    output: int
    protocol: int
    margin: int

    def decide(self, used: int) -> str:
        for value in (self.window, self.output, self.protocol, self.margin, used):
            if type(value) is not int or value < 0:
                raise ValueError("预算必须是非负整数")
        free = self.window - self.output - self.protocol - self.margin
        if free <= 0 or used > free:
            return "externalize_or_reject"
        # 只有严格超过四分之三才压缩，整数比较避免舍入误差。
        return "keep" if 4 * used <= 3 * free else "summarize"


class AgentAction(BaseModel):
    """动作枚举就是这个只读示例的能力边界。"""

    model_config = ConfigDict(
        extra="forbid", strict=True, str_strip_whitespace=True, allow_inf_nan=False
    )
    step: Literal["run_tests", "ask_user", "finish"]
    reason: str = Field(min_length=1, max_length=500)
    confidence: float = Field(ge=0, le=1)
    needs_user_input: bool


def normalize(response: dict) -> str:
    """仅适配纯文本。对未知、拒答或截断状态不作成功推断。"""
    if "choices" in response:
        choices = response["choices"]
        if not choices or choices[0].get("finish_reason") != "stop":
            raise ValueError("Chat 响应不完整")
        message = choices[0]["message"]
        if message.get("refusal") or message.get("tool_calls"):
            raise ValueError("需要单独处理拒答或工具")
        text = message.get("content")
    else:
        if response.get("status") != "completed" or response.get("refusal"):
            raise ValueError("Responses 响应不完整")
        text = response.get("output_text")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("缺少审查建议")
    return text


def call_with_retry(send: Callable, seconds=1.0, attempts=3, *, clock=monotonic, wait=sleep):
    """send 接收本次可用秒数。真实适配器还须把它传给网络超时配置。"""
    if seconds <= 0 or attempts < 1:
        raise ValueError("缺少调用预算")
    deadline = clock() + seconds
    for i in range(attempts):
        left = deadline - clock()
        if left <= 0:
            raise TimeoutError("已过截止时间")
        try:
            return send(left)
        except (TimeoutError, ConnectionError):
            pause = 0.05 * 2**i
            if i + 1 == attempts or clock() + pause >= deadline:
                raise
            wait(pause)


class FakeModel:
    """每个样本只消耗一次。测试可检查传入的采样参数和实际尝试次数。"""

    def __init__(self, *events):
        self.events = iter(events)
        self.requests = []

    def generate(self, request, timeout):
        self.requests.append((request, timeout))
        event = next(self.events)
        if isinstance(event, Exception):
            raise event
        return event


class OneTurnLoop:
    """先检查上下文预算和动作范围，再向适配器请求审查建议。
    动作只是一条数据。"""

    def __init__(self, adapter):
        self.adapter = adapter

    def run(self, goal, budget, used, *, temperature=0, top_p=None):
        if budget.decide(used) != "keep":
            raise ValueError("请先调整上下文")
        # 0 是有效的温度，只有 None 表示省略。
        params = {"temperature": temperature, "top_p": top_p}
        request = {"input": goal, **{k: v for k, v in params.items() if v is not None}}
        raw = call_with_retry(lambda left: self.adapter.generate(request, left))
        # 解析和业务校验写在重试函数之外，避免坏数据触发重复计费。
        action = AgentAction.model_validate_json(normalize(raw))
        if action.needs_user_input != (action.step == "ask_user"):
            raise ValueError("动作与追问标记不一致")
        return action


def sample(step="run_tests"):
    import json

    data = {
        "step": step,
        "reason": "先确认除数为零的约定",
        "confidence": 0.91,
        "needs_user_input": False,
    }
    return {"status": "completed", "output_text": json.dumps(data, ensure_ascii=False)}


if __name__ == "__main__":
    model = FakeModel(TimeoutError(), sample())
    action = OneTurnLoop(model).run("审查 divide", ContextBudget(4096, 512, 256, 128), 120)
    print("尝试", len(model.requests), "建议", action.step, action.confidence)
    print(action.reason)
