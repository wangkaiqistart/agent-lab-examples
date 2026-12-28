import json
from strict_json import load_action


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
        if name == "read":
            target = params.get("name")
            if set(params) != {"name"} or not isinstance(target, str) or not target.strip():
                return {"status": "rejected"}
        try:
            return {"status": "ok", "value": self.entries[name][0](**params)}
        except (TypeError, ValueError, KeyError, TimeoutError) as exc:
            return {"status": "error", "reason": type(exc).__name__}

class Agent:
    def __init__(self, name, llm_config, registry, client=None):
        options = dict(llm_config)
        self.model = options.pop("default_model", "demo")
        if client is None:
            from openai import OpenAI
            client = OpenAI(**options)
        self.name, self.llm, self.registry = name, client, registry
        self.memory = {}
        self.history = []
        self.allowed = set()
        self.rules = ""

    def configure(self, system_prompt, tools_category=None):
        menu = self.registry.get_for_llm(tools_category)
        self.allowed = {tool["name"] for tool in menu}
        self.rules = (
            f"{system_prompt}\n可用工具 {json.dumps(menu, ensure_ascii=False)}\n"
            '每次只返回 {"tool":"read","params":{"name":"guide"}} '
            '或 {"done":true,"summary":"摘要"}。'
        )

    def run(self, task, max_steps=10, *, target="guide", char_limit=12000):
        messages = [
            {"role": "system", "content": self.rules},
            {"role": "user", "content": "偏好数据 " + json.dumps(self.memory, ensure_ascii=False)},
            {"role": "user", "content": task},
        ]
        self.history = messages
        trace = []
        evidence = None

        def stop(status, steps, **extra):
            return {"status": status, "steps": steps, "trace": trace, **extra}

        for step in range(1, max_steps + 1):
            # 第一个动作前先检查原始任务，后续只按完整的请求和结果成对裁剪。
            while sum(len(m["content"]) for m in messages) > char_limit:
                if len(messages) <= 5:
                    return stop("budget_exceeded", step - 1)
                del messages[3:5]
            response = self.llm.chat.completions.create(
                model=self.model, messages=list(messages), temperature=0
            )
            choice = response.choices[0] if response.choices else None
            if (not choice or choice.finish_reason != "stop"
                    or getattr(choice.message, "refusal", None)
                    or getattr(choice.message, "tool_calls", None)
                    or getattr(choice.message, "function_call", None) is not None):
                return stop("incomplete", step)

            content = choice.message.content
            action = self._parse_response(content)
            if action["type"] == "unknown":
                return stop("invalid_response", step)
            if action["type"] == "done":
                if evidence is None:
                    return stop("unverified", step)
                return stop("ok", step, result=action["summary"], evidence=evidence)

            name, args = action["name"], action["params"]
            row = {"step": step, "tool": name, "params": args}
            if len(trace) >= 2 and all(
                item["tool"] == name and item["params"] == args for item in trace[-2:]
            ):
                trace.append({**row, "status": "skipped"})
                return stop("repeated", step)

            result = self.registry.execute(name, args, self.allowed)
            trace.append({**row, **result})
            if result["status"] != "ok":
                return stop(result["status"], step)
            value = result["value"]
            if name == "read" and args == {"name": target}:
                # 这项任务必须读到指定文档，其他查询的成功不能代替它。
                if not isinstance(value, str) or not value.strip():
                    return stop("unverified", step)
                evidence = value
            messages.extend([
                {"role": "assistant", "content": content},
                {"role": "user", "content": "工具观察 " + json.dumps(value, ensure_ascii=False)},
            ])
        return stop("max_steps_reached", max_steps)

    def _parse_response(self, content: str) -> dict:
        try:
            data = load_action(content)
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
