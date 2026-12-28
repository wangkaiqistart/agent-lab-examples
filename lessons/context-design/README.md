# 上下文工程与提示词工程

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/context-design/) · [对应源码研究](https://agent.wwkq.top/research/context-pack/)

先读 [实现提示词](prompt.txt)，再对照 [context_budget.py](context_budget.py)。

在本目录用 Python 3.12+ 运行 `python3 context_budget.py`。

预期最后一行输出

    保留 4 组｜舍弃 记忆、历史｜预留回复 200

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在 `example/` 目录中操作。

`python3 test_context.py` 检查连续六轮的规则去重、状态刷新、出错提醒和预算超限。

- `example/context_manager.py`
- `example/test_context.py`
