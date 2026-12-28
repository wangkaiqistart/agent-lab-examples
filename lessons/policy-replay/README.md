# Agent 可观测性与回放

部署与可观测性 · [阅读笔记](https://agent.wwkq.top/kb/lesson/policy-replay/) · [对应源码研究](https://agent.wwkq.top/research/policy-replay/)

先读 [实现提示词](prompt.txt)，再对照 [replay.py](replay.py)。

在本目录用 Python 3.12+ 运行 `python3 replay.py`。

预期最后一行输出

    首次丢失在重排，回放引用 v2，通知 0 次

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
