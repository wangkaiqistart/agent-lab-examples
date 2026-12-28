# 长期记忆与跨会话复用

上下文、记忆与检索 · [阅读笔记](https://agent.wwkq.top/kb/lesson/memory-scope/) · [对应源码研究](https://agent.wwkq.top/research/memory-scope/)

先读 [实现提示词](prompt.txt)，再对照 [recall.py](recall.py)。

在本目录用 Python 3.12+ 运行 `python3 recall.py`。

预期最后一行输出

    只复用同项目且来源有效的记忆

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
