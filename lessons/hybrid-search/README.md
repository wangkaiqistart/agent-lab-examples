# 给 Codebase Agent 接入记忆与检索

上下文、记忆与检索 · [阅读笔记](https://agent.wwkq.top/kb/lesson/hybrid-search/) · [对应源码研究](https://agent.wwkq.top/research/hybrid-search/)

先读 [实现提示词](prompt.txt)，再对照 [context.py](context.py)。

在本目录用 Python 3.12+ 运行 `python3 context.py`。

预期最后一行输出

    测试命令可复用，第二次只引用 policy@v2

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
