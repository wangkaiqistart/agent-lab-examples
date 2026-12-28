# RAG 的分块、向量化、检索与生成

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/rag-basics/) · [对应源码研究](https://agent.wwkq.top/research/agent-decisions/)

先读 [实现提示词](prompt.txt)，再对照 [hybrid_search.py](hybrid_search.py)。

在本目录用 Python 3.12+ 运行 `python3 hybrid_search.py`。

预期最后一行输出

    向量首位 A｜融合首位 B｜Hit@1 0 → 1

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在 `example/` 运行 `python3 manual.py`。将 `version` 从 2 改成 1，答案会从 r1 的 1 件切到 r0 的 2 件。传入 `True` 应报错。实验没有调用在线嵌入或生成服务。

- `example/manual.py`
