from collections import deque
import re


class PlanningAgent:
    def __init__(self, llm, tools):
        self.llm = llm
        self.tools = tools

    def plan(self, task, log, remaining):
        request = (
            f"任务 {task}。可用工具 {list(self.tools)}。已处理 {log}。"
            f"旧待办 {list(remaining)}。只给出新的待办，每行写 步骤编号: 内容。"
        )
        text = self.llm.chat([{"role": "user", "content": request}])
        if not isinstance(text, str):
            return deque()
        lines = [s.strip() for s in text.splitlines() if s.strip()]
        if any(not re.fullmatch(r"步骤[1-9]\d*[:：]\s*\S.*", s) for s in lines):
            return deque()
        return deque(lines)

    def run(self, task, max_steps=10):
        log = []

        def finish(status):
            return {"status": status, "steps": len(log), "results": log}

        pending = self.plan(task, log, [])
        if not pending:
            return finish("invalid_plan")
        while pending:
            if len(log) >= max_steps:
                return finish("max_steps")
            step = pending.popleft()
            row = {"step": len(log) + 1, "plan": step}
            try:
                output = self.llm.chat([
                    {"role": "user", "content": (
                        f"{task}，最近的记录 {log[-3:]}，模拟执行 {step}。"
                        "返回结构化回执。成功给出 status=ok 和非空 output，"
                        "更换剩余步骤用 plan_needs_update，失败用 failed。"
                    )}
                ])
            except Exception as exc:
                log.append({**row, "error": type(exc).__name__})
                return finish("failed")

            # 一句自由文本没有可靠的执行状态。先记下原始回执，再核对字段。
            log.append({**row, "result": output})
            if not isinstance(output, dict):
                return finish("failed")
            if output.get("status") == "plan_needs_update":
                if len(log) >= max_steps:
                    return finish("max_steps")
                pending = self.plan(task, log, pending)
                if not pending:
                    return finish("invalid_plan")
            else:
                text = output.get("output")
                if output.get("status") != "ok" or not isinstance(text, str) or not text.strip():
                    return finish("failed")
        return finish("success")
