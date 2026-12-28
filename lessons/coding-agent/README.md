# Coding Agent 的代码理解、修改与验证

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/coding-agent/) · [对应源码研究](https://agent.wwkq.top/research/code-eval/)

先读 [实现提示词](prompt.txt)，再对照 [coding_agent.py](coding_agent.py)。

在本目录用 Python 3.12+ 运行 `python3 coding_agent.py`。

预期最后一行输出

    旧版边界失败｜只改 policy.py｜新版三项通过

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
