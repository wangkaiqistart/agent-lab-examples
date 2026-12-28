# 会话、用户和项目记忆

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/memory-scopes/) · [对应源码研究](https://agent.wwkq.top/research/working-memory/)

先读 [实现提示词](prompt.txt)，再对照 [memory_scope.py](memory_scope.py)。

在本目录用 Python 3.12+ 运行 `python3 memory_scope.py`。

预期最后一行输出

    新会话 2 条｜切换项目 1 条｜过期 0 条

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
