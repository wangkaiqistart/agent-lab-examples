from command import parse, read_text


class Agent:
    def __init__(self, name, tools, llm_client, model="demo"):
        self.name, self.tools = name, dict(tools)
        self.llm, self.model = llm_client, model
        self.working_memory = []

    def ask(self, messages):
        response = self.llm.chat.completions.create(
            model=self.model, messages=list(messages), temperature=0
        )
        return read_text(response)

    def run(self, task, max_steps=10):
        # 每次运行单独取证，不能借用上一次成功的读取记录。
        self.working_memory = []
        try:
            plan = self.ask([{"role": "user", "content": f"为{task}拟定查阅计划"}])
        except ValueError as exc:
            return f"计划无效：{exc}"

        rules = (
            "查询配置所在的文件，读取环境名。每次只返回一个动作。"
            "先用 <tool>search</tool><params>配置</params> 查找文件，"
            "再用 <tool>read</tool><params>文件名</params> 读它。"
            "最后只返回 <done>环境名</done>。"
        )
        messages = [
            {"role": "system", "content": rules},
            {"role": "user", "content": task + "\n参考计划：" + plan},
        ]
        path = environment = None
        for step in range(max_steps):
            try:
                text = self.ask(messages)
                name, value = parse(text)
            except ValueError as exc:
                return f"任务未完成：{exc}"

            if name == "done":
                if environment is None or value != environment:
                    return "任务未完成：缺少对应读取，或答案与回执不符"
                return environment

            # 工具即使已注册，本步骤也只允许访问刚查到的目标。
            expected = ("search", "配置") if path is None else ("read", path)
            if (name, value) != expected or name not in self.tools or environment is not None:
                return "任务未完成：工具、顺序或目标不符"

            row = {"step": step + 1, "action": name, "params": value}
            self.working_memory.append(row)
            try:
                result = self.tools[name](value)
                if not isinstance(result, str) or not result.strip():
                    raise ValueError("空回执")
            except Exception as exc:
                row["error"] = type(exc).__name__
                return "任务未完成：工具没有返回有效结果"
            row["result"] = result
            if name == "search":
                # 本例规定配置只来自 config。搜索命中说明文件时不能继续读取。
                if result != "config":
                    row["error"] = "unexpected_path"
                    return "任务未完成：未找到指定配置文件"
                path = result
            else:
                environment = result.strip()
            messages.extend([
                {"role": "assistant", "content": text},
                {"role": "user", "content": "工具观察：" + result},
            ])
        return f"任务未在 {max_steps} 步内完成"
