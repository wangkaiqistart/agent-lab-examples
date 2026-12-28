"""Agent 核心循环 —— LLM + Context + Tool 三者的工程整合"""
import json
from datetime import datetime
from openai import OpenAI

class ToolRegistry:
    def __init__(self):
        self.entries = {}

    def register(self, name, handler, category="read"):
        if name in self.entries:
            raise ValueError("重复的工具名")
        self.entries[name] = (handler, category)

    def get_for_llm(self, category=None):
        return [{"name": name, "description": fn.__doc__ or ""}
                for name, (fn, group) in self.entries.items()
                if category is None or group == category]

    def execute(self, name, params, allowed):
        if name not in allowed or name not in self.entries or not isinstance(params, dict):
            return {"status": "rejected"}
        try:
            return {"status": "ok", "value": self.entries[name][0](**params)}
        except (TypeError, ValueError, KeyError) as exc:
            return {"status": "error", "reason": type(exc).__name__}

class Agent:
    """一个完整的 Agent 实现，展示 LLM/Context/Tool 的实际协作"""

    def __init__(self, name: str, llm_config: dict, registry: ToolRegistry, client=None):
        self.name = name
        self.allowed = set()
        options = dict(llm_config)
        options.pop("default_model", None)
        self.llm = client or OpenAI(**options)
        self.registry = registry
        self.model = llm_config.get("default_model", "deepseek-chat")

        # Context 组件
        self.system_prompt = ""
        self.history: list[dict] = []
        self.memory: dict = {}

    def configure(self, system_prompt: str, tools_category: str = None):
        """配置 Agent——设定行为规则和可用工具"""
        tool_list = self.registry.get_for_llm(tools_category)
        self.allowed = {item["name"] for item in tool_list}
        self.system_prompt = f"""{system_prompt}

## 可用工具
{json.dumps(tool_list, ensure_ascii=False, indent=2)}

## 调用格式
需要工具时输出:
{{"tool":"工具名","params":{{"参数":"值"}}}}
任务完成时输出：
{{"done":true,"summary":"完成摘要"}}
"""

    def run(self, task: str, max_steps: int = 10) -> dict:
        """执行任务——返回完整的执行轨迹"""
        messages = [
            {"role": "system", "content": self.system_prompt},
            # 注入记忆
            {"role": "system", "content": f"[记忆]\n{json.dumps(self.memory, ensure_ascii=False)}"},
            {"role": "user", "content": task},
        ]

        self.history = messages
        trace = []  # 记录每一步做了什么——调试用

        for step in range(max_steps):
            # ===== LLM 推理 =====
            if self._token_count(messages) > 100000:
                messages[:] = self._compress_history(messages)
                if self._token_count(messages) > 100000:
                    return {"status": "budget_exceeded", "steps": step, "trace": trace}
            resp = self.llm.chat.completions.create(
                model=self.model, messages=messages, temperature=0,
            )
            choice = resp.choices[0] if resp.choices else None
            # 这里约定工具请求也是纯文本 JSON，只有正常结束的文本可以解析。
            if (not choice or choice.finish_reason != "stop"
                    or getattr(choice.message, "refusal", None)
                    or getattr(choice.message, "tool_calls", None)):
                return {"status": "incomplete", "steps": step + 1, "trace": trace}
            content = choice.message.content or ""

            # ===== 尝试解析工具调用或完成信号 =====
            tool_call = self._parse_response(content)

            if tool_call["type"] == "unknown":
                return {"status": "invalid_response", "steps": step + 1, "trace": trace}
            if tool_call["type"] == "done":
                # 这个练习要求至少一次查询成功。实际验收还要比对目标和返回值。
                if not any(item.get("status") == "ok" for item in trace):
                    return {"status": "unverified", "steps": step + 1, "trace": trace}
                trace.append({"step": step, "action": "done", "result": tool_call["summary"]})
                return {
                    "status": "ok",
                    "result": tool_call["summary"],
                    "steps": step + 1,
                    "trace": trace,
                }

            if tool_call["type"] == "tool":
                tool_name = tool_call["name"]
                params = tool_call["params"]

                # 第三次相同请求在执行前拦截，不让工具多跑一次。
                request = {"step": step, "tool": tool_name, "params": params}
                if self._is_stuck([*trace, request]):
                    trace.append({**request, "status": "skipped"})
                    return {"status": "repeated", "steps": step + 1, "trace": trace}

                # ===== 工具执行（通过 Registry 统一管理） =====
                result = self.registry.execute(tool_name, params, self.allowed)
                trace.append({
                    "step": step, "tool": tool_name,
                    "params": params, "status": result["status"],
                })

                # ===== 结果回传（更新 Context） =====
                messages.append({"role": "assistant", "content": content})
                messages.append({
                    "role": "user",
                    "content": "[工具观察] " + json.dumps(result, ensure_ascii=False),
                })

                if result["status"] != "ok":
                    return {"status": result["status"], "steps": step + 1, "trace": trace}

        return {
            "status": "max_steps_reached",
            "steps": max_steps,
            "trace": trace,
        }

    def _parse_response(self, content: str) -> dict:
        """解析 LLM 输出——工具调用 or 完成"""
        try:
            data = json.loads(content)
            if not isinstance(data, dict):
                return {"type": "unknown"}
            if set(data) == {"done", "summary"} and data["done"] is True:
                text = data["summary"]
                if isinstance(text, str) and text.strip():
                    return {"type": "done", "summary": text.strip()}
            if set(data) == {"tool", "params"} and isinstance(data["params"], dict):
                if isinstance(data["tool"], str) and data["tool"].strip():
                    return {"type": "tool", "name": data["tool"], "params": data["params"]}
        except (TypeError, ValueError):
            pass
        return {"type": "unknown", "content": content}

    def _token_count(self, messages: list[dict]) -> int:
        """粗略 Token 计数"""
        return sum(len(m["content"]) // 2 for m in messages)

    def _compress_history(self, messages: list[dict]) -> list[dict]:
        """压缩长对话——保留 System + 最近几轮"""
        # 固定保留规则、记忆、原任务，再取最近的四组请求和观察。
        return messages[:3] + messages[3:][-8:]

    def _is_stuck(self, trace: list[dict]) -> bool:
        """检测是否陷入重复循环"""
        if len(trace) < 3:
            return False
        recent = trace[-3:]
        return all(
            t.get("tool") == recent[0].get("tool")
            and t.get("params") == recent[0].get("params")
            for t in recent
        )
