"""带 Reflection 的 Agent Loop"""
class ReflectiveAgent:
    """Agent 每完成一步可选'反思'，发现错误后自动修正"""

    def __init__(self, llm, tools, max_self_correct=2):
        self.llm = llm
        self.tools = tools
        self.max_self_correct = max_self_correct

    def run(self, task: str) -> str:
        messages = [
            {"role": "system", "content": self._system_prompt()},
            {"role": "user", "content": task},
        ]

        last_draft = None
        corrections = 0

        for _ in range(12):
            if corrections > self.max_self_correct:
                break
            resp = self.llm.chat(messages)
            content = resp

            # 检查是否包含工具调用
            if self._has_tool_call(content):
                # 执行工具，继续循环
                tool_name, params = self._parse_tool(content)
                result = self.tools[tool_name](**params)
                messages += [
                    {"role": "assistant", "content": content},
                    {"role": "user", "content": f"[工具观察] {result}"},
                ]
                continue

            # 看起来是最终答案——触发 Reflection
            if content == last_draft:
                # 修正后内容没变化 → 停止反思
                return content

            last_draft = content
            corrections += 1

            # 自查
            messages.append({"role": "assistant", "content": content})
            messages.append({
                "role": "user",
                "content": """请严格自查你刚才的回答:
1. 是否有事实性错误？
2. 逻辑推理是否有漏洞？
3. 是否遗漏了重要信息？

如有问题，请给出修正版本。如无问题，回复 <done>。"""
            })

        return last_draft or "达到步数上限，尚未产生草稿"

    def _system_prompt(self):
        return f"""你是 AI Agent。可用工具: {list(self.tools.keys())}。
工具调用格式: <tool>name</tool><params>{{...}}</params>"""

    def _has_tool_call(self, content: str) -> bool:
        return "<tool>" in content

    def _parse_tool(self, content: str) -> tuple:
        import re, json
        name = re.search(r"<tool>(.+?)</tool>", content).group(1)
        params_str = re.search(r"<params>(.+?)</params>", content, re.DOTALL)
        params = json.loads(params_str.group(1)) if params_str else {}
        return name, params
