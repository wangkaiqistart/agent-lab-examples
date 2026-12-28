# 修改了计划，旧证据还能用吗？

先复现过期问题，再修补、做边界验证和回归。上游重新验证失败，交付还算完成吗？对照依赖图、计划版本和最新证据。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/planning/)

相关笔记　[Planning 与任务拆解](https://agent.wwkq.top/kb/lesson/planning/)

## 复现

熟悉按顺序运行的测试即可。先标出哪一步的结果会被后续步骤引用。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python plan.py
python -m unittest discover -v
```

## 从代码里找证据

### 拒绝重复依赖和环

[`plan.py · validate`](plan.py)　先在候选副本上做拓扑排序。引用未知步骤和形成环都要在提交前被拒绝。

### 由事实决定下一步

[`plan.py · ready`](plan.py)　仅当所有前置步骤均完成且当前项未通过才可执行。改写计划文本不能直接设置完成状态。

### 提交新版本

[`plan.py · revise`](plan.py)　核对期望版本与剩余修订预算，新图通过后再一起换掉依赖和活动证据。

### 坏计划不能消耗修订额度

[`test_plan.py · test_failed_revisions_preserve_the_current_plan`](test_plan.py)　先留一条已完成记录，依次尝试引入环、重复依赖和错版本。核对计划、版本、额度、已完成集合和历史均不变。

### 验证证据会失效

[`test_plan.py · test_late_failure`](test_plan.py)　上游出现更新的失败记录时，已经依赖旧结果的下游证据一并撤销。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 6 项，关键用例见 [`test_plan.py`](test_plan.py)。

```text
完成 5 待执行 []
完成 3 待执行 ['边界']
版本 2 待执行 ['复现']
```

## 关键测试

**计划全部完成后，修补步骤又收到失败结果，应该撤销哪些完成标记？**

向同一版本追加一条修补失败记录。历史保留六条，已完成集合只剩复现，当前只允许重新修补，依赖它的验证需要重做。

[查看断言 · `PlanningTests.test_late_failure`](test_plan.py#L25)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_plan.PlanningTests.test_late_failure
```

## 换一个条件

先让全部步骤通过，再尝试让修补依赖验证。观察失败的修订有没有改动原计划，以及合法修订后旧测试还算不算数。

## 验证边界

小型有向无环图，证据和修订都保存在内存。样本用程序注入验证结果，未执行真实补丁。
