# Agent 监控与告警

部署与可观测性 · [阅读笔记](https://agent.wwkq.top/kb/lesson/monitoring/) · [对应源码研究](https://agent.wwkq.top/research/monitoring/)

先读 [实现提示词](prompt.txt)，再对照 [alerts.py](alerts.py)。

在本目录用 Python 3.12+ 运行 `python3 alerts.py`。

预期最后一行输出

    10 个终态任务中 3 个转人工，触发告警

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
