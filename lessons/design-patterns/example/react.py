"""用固定回复练习 ReAct。每轮只接收一个动作或一条回答。"""
from strict_json import load_action
from math import isfinite
import time


def parse(reply):
    """严格区分结束信号和调用请求。"""
    if not isinstance(reply, str):
        return None
    parts = reply.strip().splitlines()
    if len(parts) == 1 and parts[0].startswith("Final Answer:"):
        answer = parts[0].partition(":")[2].strip()
        if answer and not any(key in answer for key in ("Action:", "Action Input:", "Final Answer:")):
            return {"answer": answer}
    if len(parts) != 2:
        return None
    header, _, name = parts[0].partition(":")
    label, _, raw = parts[1].partition(":")
    if header != "Action" or label != "Action Input" or not name.strip():
        return None
    try:
        args = load_action(raw)
    except ValueError:
        return None
    if not isinstance(args, dict):
        return None
    return {"tool": name.strip(), "params": args}


class ReActAgent:
    def __init__(self, llm, tools, max_steps=15, timeout_sec=120):
        if type(max_steps) is not int or max_steps < 0:
            raise ValueError("轮次必须是非负整数")
        if type(timeout_sec) not in (int, float) or not isfinite(timeout_sec) or timeout_sec < 0:
            raise ValueError("时限必须是非负有限秒数")
        self.tools = dict(tools)
        self.max_steps, self.timeout_sec = max_steps, timeout_sec
        self.llm = llm
        self.trace = []

    def observe(self, request):
        name = request["tool"]
        if name not in self.tools:
            return f"未登记工具 {name}，可选 {list(self.tools)}"
        try:
            return str(self.tools[name](**request["params"]))
        except Exception as error:
            return f"工具失败：{type(error).__name__}"

    def run(self, task):
        log = self.trace = []
        deadline = time.monotonic() + self.timeout_sec
        menu = {key: func.__doc__ or "无描述" for key, func in self.tools.items()}
        guide = ("调用时分两行写 Action: 名称 和 Action Input: JSON 对象。"
                 "依据 Observation 选择下一步，结束时单独一行写 Final Answer: 正文。"
                 f"可选工具 {menu}")
        chat = [{"role": "system", "content": guide}, {"role": "user", "content": task}]

        def finish(status, **fields):
            return {"status": status, "steps": len(log), "trace": log, **fields}

        previous, streak = None, 0
        while len(log) < self.max_steps:
            if time.monotonic() >= deadline:
                return finish("timeout")
            reply = self.llm.chat(list(chat))
            if time.monotonic() >= deadline:
                return finish("timeout")
            row = {"step": len(log), "raw": reply[:300] if isinstance(reply, str) else ""}
            log.append(row)
            command = parse(reply)
            if command is None:
                return finish("invalid_response")
            if "answer" in command:
                return finish("success", answer=command["answer"])

            # 解析后的参数按字典比较，换个空格或字段顺序仍算相同请求。
            row["action"] = command
            streak = streak + 1 if command == previous else 1
            if streak == 3:
                return finish("repeated_action")
            previous = command
            result = row["observation"] = self.observe(command)
            if time.monotonic() >= deadline:
                return finish("timeout")
            chat.append({"role": "assistant", "content": reply})
            chat.append({"role": "user", "content": "Observation: " + result})
        return finish("max_steps_reached")
