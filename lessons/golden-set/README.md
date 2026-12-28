# 黄金集、评测指标与模型裁判

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/golden-set/) · [对应源码研究](https://agent.wwkq.top/research/trial-metrics/)

先读 [实现提示词](prompt.txt)，再对照 [golden_tasks.py](golden_tasks.py)。

在本目录用 Python 3.12+ 运行 `python3 golden_tasks.py`。

预期最后一行输出

    任务 3/5｜工具 4/5｜无依据 1/4｜引用 3/4

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
