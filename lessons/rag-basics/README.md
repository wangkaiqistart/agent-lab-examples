# RAG 的分块、向量化、检索与生成

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/rag-basics/) · [对应源码研究](https://agent.wwkq.top/research/agent-decisions/)

先读 [实现提示词](prompt.txt)，再对照 [hybrid_search.py](hybrid_search.py)。

运行 `python3 hybrid_search.py`

预期最后一行输出

    向量首位 A｜融合首位 B｜Hit@1 0 → 1

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
