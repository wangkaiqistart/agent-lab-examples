import json
from inspect import signature
from strict_json import load_action
from dataclasses import dataclass

import tiktoken


def call_ids(calls, seen):
    if not isinstance(calls, list) or not calls:
        raise ValueError("需要一组请求")
    ids = set()
    for item in calls:
        key = item.get("id") if isinstance(item, dict) else None
        if not isinstance(key, str) or not key.strip() or key in seen or key in ids:
            raise ValueError("调用编号缺失或重复")
        ids.add(key)
    return ids


def validate_messages(messages):
    seen, pending = set(), set()
    started = False
    if not messages or messages[0].get("role") != "system":
        raise ValueError("开头缺少系统规则")
    for row in messages:
        role = row.get("role")
        if "tool_calls" in row and role != "assistant":
            raise ValueError("工具请求必须来自模型消息")
        if role == "tool":
            key = row.get("tool_call_id")
            if not isinstance(key, str) or key not in pending:
                raise ValueError("孤立、重复或未知结果")
            pending.remove(key)
        elif pending:
            raise ValueError("本批结果还未收齐")
        elif role == "user":
            started = True
        elif role == "assistant" and started:
            if "tool_calls" in row:
                pending = call_ids(row["tool_calls"], seen)
                seen.update(pending)
        elif role != "system" or started:
            raise ValueError("角色或位置错误")
    if not started or pending:
        raise ValueError("缺任务或未收齐回执")

@dataclass
class TokenBudget:
    max_tokens: int = 100000
    warn_threshold: float = 0.7
    critical_threshold: float = 0.9
    enc: tiktoken.Encoding | None = None

    def __post_init__(self):
        if type(self.max_tokens) is not int or self.max_tokens < 1:
            raise ValueError("输入额度必须是正整数")
        if not 0 <= self.warn_threshold < self.critical_threshold <= 1:
            raise ValueError("预警线要低于压缩线")
        # 先验证配置，免得因一个非法额度去加载词表。
        if self.enc is None:
            self.enc = tiktoken.encoding_for_model("gpt-4o")

    def count(self, messages):
        size = 0
        for row in messages:
            size += len(self.enc.encode(row.get("content") or ""))
            for call in row.get("tool_calls") or []:
                size += len(self.enc.encode(call["function"]["arguments"]))
        return size

    def check(self, messages):
        used = self.count(messages)
        percent = used / self.max_tokens
        status = "ok"
        if percent >= self.critical_threshold:
            status = "critical"
        elif percent >= self.warn_threshold:
            status = "warning"
        return {"used": used, "max": self.max_tokens, "percent": percent,
                "status": status, "remaining": self.max_tokens - used}

    def compress(self, messages):
        validate_messages(messages)
        first = next(i + 1 for i, row in enumerate(messages) if row["role"] == "user")
        cut = len(messages) - 6
        while cut > first and messages[cut]["role"] == "tool":
            cut -= 1
        if cut <= first:
            return messages
        note = {"role": "assistant", "content": "早期明细已省略，需要时请查原始记录。"}
        shorter = [*messages[:first], note, *messages[cut:]]
        validate_messages(shorter)
        return shorter

class BudgetAwareAgent:
    def __init__(self, llm, tools, max_tokens=100000):
        self.budget = TokenBudget(max_tokens=max_tokens)
        self.llm = llm
        self.tools = dict(tools)

    def run(self, task, max_steps=15):
        messages = [{"role": "system", "content": f"可用工具 {list(self.tools)}"},
                    {"role": "user", "content": task}]
        seen = set()
        for _ in range(max_steps):
            status = self.budget.check(messages)
            if status["status"] == "critical":
                messages = self.budget.compress(messages)
                if self.budget.count(messages) >= self.budget.max_tokens:
                    return "budget_exceeded"
            elif status["status"] == "warning":
                print("预算预警", status["used"])
            reply = self.llm.chat(list(messages))
            if not isinstance(reply, dict) or reply.get("role") != "assistant":
                return "invalid_response"
            if "tool_calls" not in reply:
                text = reply.get("content")
                return text.strip() if isinstance(text, str) and text.strip() else "invalid_response"

            calls = reply["tool_calls"]
            try:
                ids = call_ids(calls, seen)
            except ValueError:
                return "invalid_call_id"
            pending = []
            try:
                for item in calls:
                    fn = item["function"]
                    args = load_action(fn["arguments"])
                    if not isinstance(args, dict):
                        return "invalid_arguments"
                    tool = self.tools[fn["name"]]
                    signature(tool).bind(**args)
                    pending.append((item["id"], tool, args))
            except (KeyError, ValueError, TypeError):
                return "invalid_arguments"

            seen.update(ids)
            messages.append(reply)
            for key, tool, args in pending:
                try:
                    result = tool(**args)
                except (KeyError, ValueError, TypeError, TimeoutError) as exc:
                    result = {"error": type(exc).__name__}
                messages.append({"role": "tool", "tool_call_id": key,
                                 "content": json.dumps(result, ensure_ascii=False)})
            validate_messages(messages)
        return "max_steps"
