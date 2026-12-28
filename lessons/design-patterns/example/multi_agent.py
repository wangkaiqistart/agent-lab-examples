from concurrent.futures import ThreadPoolExecutor, wait
import json
from math import isfinite


class MultiAgentOrchestrator:
    def __init__(self, agents, merge_llm):
        self.agents = agents
        self.merge_llm = merge_llm

    def run_parallel(self, task, agent_names=None, timeout_sec=30):
        names = list(self.agents if agent_names is None else agent_names)
        if not names or len(set(names)) != len(names) or set(names) - self.agents.keys():
            raise ValueError("请列出已登记且不重复的审查角色")
        if type(timeout_sec) not in (int, float) or not isfinite(timeout_sec) or timeout_sec < 0:
            raise ValueError("时限必须是非负有限秒数")

        reports, errors = {}, {}
        pool = ThreadPoolExecutor(max_workers=min(len(names), 4))
        try:
            jobs = {pool.submit(self.agents[key].run, task): key for key in names}
            done, pending = wait(jobs, timeout=timeout_sec)
            for job in pending:
                errors[jobs[job]] = "TimeoutError"
            for job in done:
                key = jobs[job]
                try:
                    report = job.result()
                    if not isinstance(report, str) or not report.strip():
                        raise ValueError("没有审查意见")
                    reports[key] = report
                except Exception as exc:
                    errors[key] = type(exc).__name__
        finally:
            # 取消还没开始的工作。已在运行的调用需要客户端自己限制耗时。
            pool.shutdown(wait=False, cancel_futures=True)

        partial = {"individual_results": reports, "errors": errors}
        if not reports:
            return {**partial, "merged": None}
        summary = self.merge_llm.chat([
            {"role": "system", "content": "标出每个结论的来源和冲突，列出未完成的检查。"},
            {"role": "user", "content": json.dumps({"task": task, **partial},
                                                    ensure_ascii=False, sort_keys=True)},
        ])
        return {**partial, "merged": summary}
