import json


class ContextManager:
    """用已核准的系统规则组装请求。仅接收同一会话的本地消息。"""

    def __init__(self, system_prompt, tools, memory=None):
        # 同一会话沿用初始规则和获准的工具，保存当时的配置。
        self.system_prompt = system_prompt
        self.tools = json.dumps(tools, ensure_ascii=False)
        self.preferences = json.dumps(memory, ensure_ascii=False) if memory else None
        self.round = 0
        self.last_state_injection = 0
        self.errors = 0

    def record_success(self):
        self.errors = 0

    def record_error(self):
        self.errors += 1

    def build(self, task, history=None, *, budget=None, new_request=False):
        if not isinstance(task, str) or not task.strip():
            raise ValueError("任务不能为空")
        # 暂存在局部变量。组装或计数失败时，轮次和提醒都不能提前消耗。
        turn = self.round + 1
        messages = [{"role": "system", "content": f"{self.system_prompt}\n工具：{self.tools}"}]
        if turn == 1 and self.preferences:
            messages.append({"role": "system", "content": f"[用户偏好]\n{self.preferences}"})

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

        if budget is not None:
            used, limit = budget.count(messages), budget.max_tokens
            if type(used) is not int or type(limit) is not int or min(used, limit) < 0:
                raise ValueError("用量和上限必须是非负整数")
            if used > limit:
                raise ValueError("本轮上下文超出预算")
        self.round = turn
        if refresh:
            self.last_state_injection = turn
        if self.errors >= 3:
            self.errors = 0
        return messages
