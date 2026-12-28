# Agent 自主性的五个层级

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/autonomy/) · [对应源码研究](https://agent.wwkq.top/research/refund-approval/)

先读 [实现提示词](prompt.txt)，再对照 [autonomy.py](autonomy.py)。

在本目录用 Python 3.12+ 运行 `python3 autonomy.py`。

预期最后一行输出

    调用工具 L3｜多助手 L4｜持续任务 L5 仍需审批

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
