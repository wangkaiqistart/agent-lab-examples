import json


class ContextManager:
    """用已核准的系统规则组装请求。仅接收同一会话的本地消息。"""

    def __init__(self, system_prompt: str, tools: list[dict], memory: dict | None = None):
        self.system_prompt = system_prompt
        self.tools = tools
        self.memory = memory or {}
        self.round = self.errors = self.last_state_injection = 0

    def record_error(self):
        self.errors += 1

    def record_success(self):
        self.errors = 0

    def build(self, task: str, history: list[dict] | None = None,
              *, budget=None, new_request: bool = False) -> list[dict]:
        if not isinstance(task, str) or not task.strip():
            raise ValueError("任务不能为空")
        # 暂存在局部变量。组装或计数失败时，轮次和提醒都不能提前消耗。
        turn = self.round + 1
        tools = json.dumps(self.tools, ensure_ascii=False)
        messages = [{"role": "system", "content": f"{self.system_prompt}\n工具：{tools}"}]
        if turn == 1 and self.memory:
            prefs = json.dumps(self.memory, ensure_ascii=False)
            messages.append({"role": "system", "content": f"[用户偏好]\n{prefs}"})

        refresh = turn == 1 or turn - self.last_state_injection >= 5
        if refresh:
            state = f"[状态] 第 {turn} 轮 | 连续错误: {self.errors}"
            messages.append({"role": "system", "content": state})
        if self.errors >= 3:
            messages.append({"role": "system", "content": "多次失败，请尝试不同的方法。"})

        # 历史中上轮的控制块已过期。保留用户、助手及成组工具消息的原顺序。
        prior = [m for m in history or [] if m["role"] != "system"]
        messages.extend(prior)
        latest = next((m["content"] for m in reversed(prior) if m["role"] == "user"), None)
        if new_request or task != latest:
            messages.append({"role": "user", "content": task})

        if budget is not None and budget.count(messages) > budget.max_tokens:
            raise ValueError("本轮上下文超出预算")
        self.round = turn
        if refresh:
            self.last_state_injection = turn
        if self.errors >= 3:
            self.errors = 0
        return messages
