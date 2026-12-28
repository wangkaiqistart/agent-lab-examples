# Token、上下文与模型选择

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/context-window/) · [对应源码研究](https://agent.wwkq.top/research/model-math/)

先读 [实现提示词](prompt.txt)，再对照 [evidence_check.py](evidence_check.py)。

在本目录用 Python 3.12+ 运行 `python3 evidence_check.py`。

预期最后一行输出

    无依据回答 2 → 0｜完整答对 5/5

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
