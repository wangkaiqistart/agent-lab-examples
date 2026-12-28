# RAG 检索与重排

上下文、记忆与检索 · [阅读笔记](https://agent.wwkq.top/kb/lesson/retrieval-rank/) · [对应源码研究](https://agent.wwkq.top/research/retrieval-rank/)

先读 [实现提示词](prompt.txt)，再对照 [retrieve.py](retrieve.py)。

在本目录用 Python 3.12+ 运行 `python3 retrieve.py`。

预期最后一行输出

    规则 [auth]，测试限制 [tests]，证据不足时拒答

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
