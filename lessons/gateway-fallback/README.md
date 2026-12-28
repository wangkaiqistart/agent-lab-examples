# 大模型网关（LLM Gateway）

模型调用与网关 · [阅读笔记](https://agent.wwkq.top/kb/lesson/gateway-fallback/) · [对应源码研究](https://agent.wwkq.top/research/gateway-fallback/)

先读 [实现提示词](prompt.txt)，再对照 [fallback.py](fallback.py)。

在本目录用 Python 3.12+ 运行 `python3 fallback.py`。

预期最后一行输出

    首段前切换，首段后中止

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
