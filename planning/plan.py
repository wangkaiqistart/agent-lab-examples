"""依赖图和完成记录分开存放。这里选择保守策略，修订后重新取全部证据。"""

from graphlib import TopologicalSorter


def validate(graph):
    """先在候选副本上做拓扑排序。
    引用未知步骤和形成环都要在提交前被拒绝。"""
    if not graph:
        raise ValueError("空计划")
    clean = {k: tuple(deps) for k, deps in graph.items()}
    for deps in clean.values():
        if not set(deps) <= clean.keys() or len(set(deps)) != len(deps):
            raise ValueError("依赖不存在或重复")
    # graphlib 遇到环会抛 CycleError，此时原有计划尚未改变。
    tuple(TopologicalSorter(clean).static_order())
    return clean


class PlanStore:
    def __init__(self, graph, budget=2):
        if type(budget) is not int or budget < 0:
            raise ValueError("修订预算必须是非负整数")
        self.graph = validate(graph)
        self.revision = 1
        self.left = budget
        self.done = set()
        self.history = []

    def ready(self):
        """仅当所有前置步骤均完成且当前项未通过才可执行。
        改写计划文本不能直接设置完成状态。"""
        return [
            k for k, deps in self.graph.items() if k not in self.done and set(deps) <= self.done
        ]

    def revise(self, revision, graph):
        """核对期望版本与剩余修订预算，新图通过后再一起换掉依赖和活动证据。"""
        if type(revision) is not int or revision != self.revision or self.left <= 0:
            raise ValueError("版本或预算不符")
        candidate = validate(graph)
        self.graph = candidate
        self.left -= 1
        self.revision += 1
        self.done.clear()

    def complete(self, step, revision, passed):
        if (
            type(revision) is not int
            or revision != self.revision
            or step not in self.graph
            or type(passed) is not bool
        ):
            raise ValueError("证据不适用")
        if not set(self.graph[step]) <= self.done:
            raise ValueError("缺少前置证据")
        self.history.append((revision, step, passed))
        if passed:
            self.done.add(step)
        else:
            self.done.discard(step)
            # 按拓扑顺序传播失效。只删直接子节点会错误保留孙节点的通过状态。
            for node in TopologicalSorter(self.graph).static_order():
                if not set(self.graph[node]) <= self.done:
                    self.done.discard(node)


GRAPH = {
    "复现": [],
    "修补": ["复现"],
    "边界": ["修补"],
    "回归": ["修补"],
    "交付": ["边界", "回归"],
}
if __name__ == "__main__":
    plan = PlanStore(GRAPH)
    for stage in GRAPH:
        plan.complete(stage, 1, True)
    print("完成", len(plan.done), "待执行", plan.ready())
    plan.complete("边界", 1, False)
    print("完成", len(plan.done), "待执行", plan.ready())
    plan.revise(1, {**GRAPH, "复核": ["交付"]})
    print("版本", plan.revision, "待执行", plan.ready())
