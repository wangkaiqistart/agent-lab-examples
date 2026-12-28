# 从 Prompt 到 Graph 定位故障

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/graph-debug/) · [对应源码研究](https://agent.wwkq.top/research/agent-decisions/)

先读 [实现提示词](prompt.txt)，再对照 [layer_diagnosis.py](layer_diagnosis.py)。

在本目录用 Python 3.12+ 运行 `python3 layer_diagnosis.py`。

预期最后一行输出

    五层各命中一次｜组合故障 Context、Loop

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
