# 推理提示与可验证的答案

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/reasoning/) · [对应源码研究](https://agent.wwkq.top/research/chat-history/)

先读 [实现提示词](prompt.txt)，再对照 [reasoning_eval.py](reasoning_eval.py)。

在本目录用 Python 3.12+ 运行 `python3 reasoning_eval.py`。

预期最后一行输出

    样本 5｜答对 3 → 4｜改善 2｜退化 1

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
