import json
"""Planning 模式——先规划、后执行、错了能重新规划"""
class PlanningAgent:
    """先制定计划，再逐步执行。发现偏差时动态调整计划。"""

    def __init__(self, llm, tools):
        self.llm = llm
        self.tools = tools

    def run(self, task: str, max_steps: int = 10) -> dict:
        # ===== 阶段 1: 制定计划 =====
        plan = self._make_plan(task)
        steps = self._parse_steps(plan)
        print(f"📋 计划 ({len(steps)} 步):")
        for s in steps:
            print(f"  {s}")

        # ===== 阶段 2: 逐步执行 =====
        results = []
        messages = [
            {"role": "system", "content": self._system_prompt()},
            {"role": "user", "content": task},
        ]

        if not steps:
            return {"status": "invalid_plan", "steps": 0, "results": []}
        i = 0
        while i < len(steps):
            if i >= max_steps:
                return {"status": "max_steps", "steps": i, "results": results}
            step = steps[i]
            print(f"\n▶ 执行步骤 {i+1}/{len(steps)}: {step}")

            # 告诉模型当前进度
            messages.append({
                "role": "system",
                "content": (
                    f"[计划进度] 总共 {len(steps)} 步，当前第 {i+1} 步。\n"
                    f"完整计划: {plan}\n"
                    f"当前步骤: {step}\n"
                    f"已完成的步骤结果: {json.dumps(results[-3:], ensure_ascii=False)}"
                ),
            })

            # 执行这一步
            try:
                step_result = self._execute_step(step, messages)
                if step_result.get("status") not in ("ok", "plan_needs_update"):
                    raise ValueError("该步没有成功，停止执行")
                results.append({"step": i + 1, "plan": step, "result": step_result})

                if step_result.get("status") == "plan_needs_update":
                    # 执行结果提示计划需要调整——重新规划剩余步骤
                    remaining = steps[i + 1:]
                    new_plan = self._replan(task, plan, results, remaining)
                    if not new_plan:
                        return {"status": "invalid_plan", "steps": i + 1, "results": results}
                    steps = steps[:i + 1] + new_plan
                    plan = "\n".join(steps)
                i += 1

            except Exception as e:
                if len(results) == i:
                    results.append({"step": i + 1, "plan": step, "error": str(e)})
                return {"status": "failed", "failed_at_step": i + 1, "error": str(e), "results": results}

        return {"status": "success", "steps": len(steps), "results": results}

    def _make_plan(self, task: str) -> str:
        """制定初始计划"""
        resp = self.llm.chat([
            {"role": "system", "content": (
                "你是任务规划师。为任务制定详细的执行计划。\n"
                "每条计划格式: 步骤N: [目标] → [工具名](参数)\n"
                "考虑依赖关系——步骤A的输出是否是步骤B的输入？"
            )},
            {"role": "user", "content": task},
        ])
        return resp

    def _replan(self, task: str, original_plan: str, results: list, remaining: list) -> list:
        """根据执行结果调整剩余计划"""
        resp = self.llm.chat([
            {"role": "system", "content": "你是任务规划师。根据已完成步骤的结果，调整剩余计划。"},
            {"role": "user", "content": (
                f"原始任务: {task}\n"
                f"原计划: {original_plan}\n"
                f"已完成: {json.dumps(results, ensure_ascii=False)}\n"
                f"剩余步骤: {remaining}\n\n"
                f"根据已完成结果，剩余步骤需要调整吗？给出调整后的步骤列表（和原格式一致）。"
            )},
        ])
        return self._parse_steps(resp)

    def _parse_steps(self, plan: str) -> list[str]:
        return [line.strip() for line in plan.split("\n") if line.strip().startswith("步骤")]

    def _execute_step(self, step: str, messages: list) -> dict:
        resp = self.llm.chat(messages + [{"role": "user", "content": f"执行: {step}"}])
        # 适配器可以返回明确的重新规划信号，普通文本代表一步模拟输出。
        if isinstance(resp, dict):
            return resp
        if not isinstance(resp, str) or not resp.strip():
            raise ValueError("步骤没有结果")
        return {"status": "ok", "output": resp}

    def _system_prompt(self) -> str:
        tool_names = list(self.tools.keys())
        return f"你是执行计划的 Agent。可用工具: {tool_names}。按计划逐步执行每步。"
