# Multi-Agent 与 Subagent

多智能体与评测 · [阅读笔记](https://agent.wwkq.top/kb/lesson/delegation/) · [对应源码研究](https://agent.wwkq.top/research/delegation/)

先读 [实现提示词](prompt.txt)，再对照 [dispatch.py](dispatch.py)。

在本目录用 Python 3.12+ 运行 `python3 dispatch.py`。

预期最后一行输出

    两个审查区间重叠，串行对照不重叠

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
