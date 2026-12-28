# 预训练、监督微调与强化学习

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/training/) · [对应源码研究](https://agent.wwkq.top/research/model-math/)

先读 [实现提示词](prompt.txt)，再对照 [training_signals.py](training_signals.py)。

在本目录用 Python 3.12+ 运行 `python3 training_signals.py`。

预期最后一行输出

    预测目标 核实｜示范 1 条｜首选 先核实付款状态

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
