"""Multi-Agent 编排器——并行执行 + 结果合并 + 故障隔离"""
from concurrent.futures import ThreadPoolExecutor, as_completed

class MultiAgentOrchestrator:
    """多 Agent 编排器——并行分派任务、合并结果、故障隔离"""

    def __init__(self, agents: dict[str, "Agent"], merge_llm):
        """
        agents: {"代码审查": agent_instance, "安全审查": agent_instance, ...}
        merge_llm: 用于合并多个 Agent 结果的 LLM
        """
        self.agents = agents
        self.merge_llm = merge_llm

    def run_parallel(self, task: str, agent_names: list[str] = None) -> dict:
        """并行执行——各 Agent 独立完成任务，最后合并结果"""
        names = list(self.agents) if agent_names is None else agent_names
        if not names or len(set(names)) != len(names):
            raise ValueError("请指定不重复的参与者")
        results = {}
        errors = {}

        # 并行启动所有 Agent
        with ThreadPoolExecutor(max_workers=len(names)) as executor:
            futures = {
                executor.submit(self.agents[name].run, task): name
                for name in names
            }

            # as_completed 只交出已结束的任务。耗时上限由各请求和工具负责。
            for future in as_completed(futures):
                name = futures[future]
                try:
                    result = future.result()
                    results[name] = result
                    print(f"  {name} 完成")
                except Exception as e:
                    errors[name] = str(e)
                    print(f"  反例：{name} 失败: {e}")

        # 没有成功回执时无需调用模型补写报告。
        merged = self._merge_results(task, results, errors) if results else None

        return {
            "merged": merged,
            "individual_results": results,
            "errors": errors,
        }

    def _merge_results(self, task: str, results: dict, errors: dict) -> str:
        """让 LLM 合并多个 Agent 的结果为一份统一输出"""
        summary = "\n\n".join([
            f"## {name} 的结果\n{output}"
            for name, output in results.items()
        ])

        if errors:
            summary += "\n\n## 注意：以下 Agent 执行失败\n"
            for name, err in errors.items():
                summary += f"- {name}: {err}\n"

        merge_prompt = f"""原始任务: {task}

以下是多个专业 Agent 各自的分析结果:
{summary}

请合并为一份统一的审查报告:
1. 归纳共同发现的问题（避免重复）
2. 按严重程度排序（严重 → 一般 → 建议）
3. 标注每个问题来自哪个 Agent
4. 如果有 Agent 失败，说明该维度的审查未完成"""

        return self.merge_llm.chat([{"role": "user", "content": merge_prompt}])
