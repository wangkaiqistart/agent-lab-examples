# 让 Agent 根据证据调整检索

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/adaptive-retrieval/) · [对应源码研究](https://agent.wwkq.top/research/agent-decisions/)

先读 [实现提示词](prompt.txt)，再对照 [rag_recheck.py](rag_recheck.py)。

在本目录用 Python 3.12+ 运行 `python3 rag_recheck.py`。

预期最后一行输出

    重查后命中｜无资料和过期均停止｜歧义追问｜冲突复核

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
