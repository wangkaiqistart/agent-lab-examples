# 工具的用途、接入方式与风险

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/tool-risks/) · [对应源码研究](https://agent.wwkq.top/research/tool-call-gate/)

先读 [实现提示词](prompt.txt)，再对照 [tool_kinds.py](tool_kinds.py)。

在本目录用 Python 3.12+ 运行 `python3 tool_kinds.py`。

预期最后一行输出

    查单放行｜改址先等待再放行｜协作已登记｜真实写入 0

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
