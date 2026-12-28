import os
from command import parse, read_text
import json
from openai import OpenAI
from datetime import datetime

class Agent:
    """一个更完善的 Agent 实现"""

    def __init__(self, name: str, tools: dict, llm_client=None):
        self.name = name
        self.tools = tools
        self.llm = llm_client or OpenAI(
            api_key=os.environ["DEEPSEEK_API_KEY"], base_url="https://api.deepseek.com"
        )
        # 记忆系统
        self.working_memory: list[dict] = []
        self.user_memory: dict = {}

    def run(self, task: str, max_steps: int = 10) -> str:
        """执行任务"""
        # ===== 规划阶段 =====
        try:
            plan = self._plan(task)
        except ValueError as exc:
            return f"计划无效：{exc}"
        print(f"📋 规划: {plan}")

        # ===== 执行阶段 =====
        messages = [
            {"role": "system", "content": self._build_system_prompt()},
            {"role": "user", "content": task + "\n参考计划：" + plan},
        ]

        steps_taken = 0
        errors = []
        results = []

        while steps_taken < max_steps:
            steps_taken += 1

            # Step 1: 感知 + 思考
            resp = self.llm.chat.completions.create(
                model="deepseek-chat", messages=messages, temperature=0,
            )
            try:
                reply = read_text(resp)
                tool_name, params = parse(reply)
            except ValueError as exc:
                return f"任务未完成：{exc}"

            if tool_name == "done":
                if not results or errors:
                    return "任务未完成：没有成功的工具记录或仍有错误"
                self.working_memory.append({
                    "step": steps_taken, "action": "done",
                    "result": params, "time": str(datetime.now()),
                })
                return params  # 保留模型摘要，业务验收还要核对具体工具回执。

            if tool_name not in self.tools:
                return "任务未完成：未知工具"
            # Step 4: 执行工具（带错误处理）
            try:
                result = self.tools[tool_name](params)
                results.append({"tool": tool_name, "params": params, "result": result})
                print(f"  {tool_name}({params})")
            except Exception as e:
                errors.append({"tool": tool_name, "error": str(e)})
                result = f"[ERROR] {e}"
                print(f"  反例：{tool_name}({params}) → {e}")

            # Step 5: 反馈结果
            messages.append({"role": "assistant", "content": reply})
            messages.append({"role": "user", "content": f"[工具观察] {result}"})

            # 记入工作记忆
            self.working_memory.append({
                "step": steps_taken, "action": tool_name,
                "params": params, "result": str(result)[:200],
                "time": str(datetime.now()),
            })

        return f"任务未在 {max_steps} 步内完成。已完成: {len(results)} 步，错误: {len(errors)} 次。"

    def _plan(self, task: str) -> str:
        """规划：让 LLM 先分析任务，再生成步骤"""
        resp = self.llm.chat.completions.create(
            model="deepseek-chat",
            messages=[{
                "role": "user",
                "content": f"""任务: {task}
                可用工具: {list(self.tools.keys())}
                请制定执行计划（3-6步），每步格式: 步骤N: [目标] → [工具]"""
            }],
            temperature=0,
        )
        return read_text(resp)

    def _build_system_prompt(self) -> str:
        """构建包含记忆的 System Prompt"""
        tools_desc = "\n".join([
            f"- {name}: {func.__doc__ or '无描述'}"
            for name, func in self.tools.items()
        ])
        return f"""你是 AI Agent '{self.name}'。

## 可用工具
{tools_desc}

## 调用工具
<tool>工具名</tool>
<params>参数</params>

## 任务完成
<done>结果</done>

## 用户偏好
{json.dumps(self.user_memory, ensure_ascii=False)}"""
