"""ReAct 教学实现——含停止条件、重复检测、超时"""
import json
import time

class ReActAgent:
    """ReAct 模式的完整实现

    核心: Thought → Action → Observation 循环
    增加: 超时、步数限制、重复检测、优雅降级
    """

    def __init__(self, llm, tools: dict, max_steps: int = 15, timeout_sec: int = 120):
        self.llm = llm
        self.tools = tools
        self.max_steps = max_steps
        self.timeout_sec = timeout_sec
        self.trace: list[dict] = []

    def run(self, task: str) -> dict:
        self.trace = []
        start_time = time.monotonic()

        system_prompt = f"""每次回复只允许一种形式。
调用工具时写两行，首行为 Action: 工具名，下一行为 Action Input: 单行 JSON 对象。
回答时只写 Final Answer: 非空正文。
根据 Observation 决定下一次动作。缺少信息请追问。
可用工具 {json.dumps(self._describe_tools(), ensure_ascii=False)}"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": task},
        ]

        for step in range(self.max_steps):
            # 超时检查
            if time.monotonic() - start_time > self.timeout_sec:
                return self._result("timeout", trace=self.trace)

            content = self.llm.chat(messages)
            if time.monotonic() - start_time >= self.timeout_sec:
                return self._result("timeout", trace=self.trace)
            if not isinstance(content, str):
                return self._result("invalid_response", trace=self.trace)
            self.trace.append({"step": step, "raw": content[:300]})
            content = content.strip()
            if content.startswith("Final Answer:"):
                answer = content.removeprefix("Final Answer:").strip()
                if not answer or any(x in answer for x in ("Action:", "Action Input:", "Final Answer:")):
                    return self._result("invalid_response", trace=self.trace)
                return self._result("success", answer=answer, trace=self.trace)
            action = self._parse_action(content)
            if action is None:
                return self._result("invalid_response", trace=self.trace)

            # 重复检测
            self.trace[-1]["action"] = action
            if self._is_repeating(action):
                return self._result("repeated_action", trace=self.trace)

            try:
                tool_func = self.tools.get(action["tool"])
                if not tool_func:
                    obs = f"错误: 工具 '{action['tool']}' 不存在。可用工具: {list(self.tools.keys())}"
                else:
                    obs = str(tool_func(**action.get("params", {})))
            except Exception as e:
                obs = f"错误: {type(e).__name__}: {e}"

            if time.monotonic() - start_time >= self.timeout_sec:
                return self._result("timeout", trace=self.trace)
            # Observation → 反馈给 LLM
            messages += [
                {"role": "assistant", "content": content},
                {"role": "user", "content": f"Observation: {obs}"},
            ]

        return self._result("max_steps_reached", trace=self.trace)

    def _result(self, status, **kwargs):
        return {"status": status, "steps": len(self.trace), **kwargs}

    def _describe_tools(self) -> list[dict]:
        return [
            {"name": name, "description": func.__doc__ or "无描述"}
            for name, func in self.tools.items()
        ]

    def _parse_action(self, content: str) -> dict | None:
        # 不把缺失参数偷偷替换成空对象，否则无参写工具也可能被调用。
        lines = content.splitlines()
        if len(lines) != 2 or "Final Answer:" in content:
            return None
        name, body = lines
        if not name.startswith("Action:") or not body.startswith("Action Input:"):
            return None
        tool = name.removeprefix("Action:").strip()
        try:
            params = json.loads(body.removeprefix("Action Input:"))
        except ValueError:
            return None
        if not tool or not isinstance(params, dict):
            return None
        return {"tool": tool, "params": params}

    def _is_repeating(self, action: dict) -> bool:
        """检测连续3次相同操作"""
        return len(self.trace) >= 3 and all(
            row.get("action") == action for row in self.trace[-3:]
        )
