"""Token 预算中间件——在 Agent Loop 中实时监控和管理 Token"""
import tiktoken
from dataclasses import dataclass, field

@dataclass
class TokenBudget:
    """Token 预算管理器——嵌入 Agent Loop 中"""
    max_tokens: int = 100000        # 硬上限（低于模型标称，留缓冲区）
    warn_threshold: float = 0.7     # 70% 时警告
    critical_threshold: float = 0.9 # 90% 时强制压缩
    enc: tiktoken.Encoding = field(default_factory=lambda: tiktoken.encoding_for_model("gpt-4o"))

    def count(self, messages: list[dict]) -> int:
        total = 0
        for m in messages:
            total += len(self.enc.encode(m.get("content") or ""))
            # Function Calling: 也计入 tool_calls
            if m.get("tool_calls"):
                for tc in m["tool_calls"]:
                    total += len(self.enc.encode(
                        tc.get("function", {}).get("arguments", "") or ""
                    ))
        return total

    def check(self, messages: list[dict]) -> dict:
        """检查当前 messages 的 Token 状态"""
        used = self.count(messages)
        pct = used / self.max_tokens

        return {
            "used": used,
            "max": self.max_tokens,
            "percent": pct,
            "status": (
                "critical" if pct >= self.critical_threshold
                else "warning" if pct >= self.warn_threshold
                else "ok"
            ),
            "remaining": self.max_tokens - used,
        }

    def compress(self, messages):
        """保留开头规则与原任务，按整组保留最近的调用和结果。"""
        split = next((i + 1 for i, m in enumerate(messages) if m["role"] == "user"), 0)
        if not split or len(messages) <= split + 6:
            return messages
        boundary = len(messages) - 6
        while boundary > split and messages[boundary]["role"] == "tool":
            boundary -= 1
        if boundary == split:
            return messages
        summary = self._summarize(messages[split:boundary])
        return messages[:split] + [summary] + messages[boundary:]

    def _summarize(self, old):
        # 仅提取调用名称，演示聚合。实际应用还要保留已确认的事实。
        names = [tc["function"]["name"] for msg in old for tc in msg.get("tool_calls", [])]
        return {"role": "assistant", "content": f"已请求 {len(names)} 次工具，最近有 {names[-3:]}"}

class BudgetAwareAgent:
    def __init__(self, llm, tools, max_tokens=100000):
        self.llm = llm
        self.tools = tools
        self.budget = TokenBudget(max_tokens=max_tokens)

    def run(self, task, max_steps=15):
        import json
        messages = [{"role": "system", "content": f"可用工具：{list(self.tools)}"},
                    {"role": "user", "content": task}]
        seen = set()  # 压缩历史时也要保留已执行的编号。
        for _ in range(max_steps):
            status = self.budget.check(messages)
            if status["status"] == "critical":
                messages = self.budget.compress(messages)
                if self.budget.count(messages) >= self.budget.max_tokens:
                    return "budget_exceeded"
            elif status["status"] == "warning":
                print("预算预警", status["used"])
            # 适配器返回一条可序列化的 assistant 消息。
            reply = self.llm.chat(messages)
            calls = reply.get("tool_calls")
            if not calls:
                return reply.get("content") or "invalid_response"
            # 先验完整批次，再执行第一条，防止中途发现重复时已有副作用。
            ids = [item.get("id") for item in calls if isinstance(item, dict)]
            if (len(ids) != len(calls) or any(not isinstance(i, str) or not i.strip() for i in ids)
                    or len(set(ids)) != len(ids) or seen.intersection(ids)):
                return "invalid_call_id"
            seen.update(ids)
            messages.append(reply)
            for item in calls:
                try:
                    fn = item["function"]
                    args = json.loads(fn["arguments"])
                    result = self.tools[fn["name"]](**args)
                except (KeyError, ValueError, TypeError) as exc:
                    result = {"error": type(exc).__name__}
                messages.append({"role": "tool", "tool_call_id": item["id"],
                                 "content": json.dumps(result, ensure_ascii=False)})
        return "max_steps"
