# MCP、A2A 与 AG-UI 的分工

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/protocols/) · [对应源码研究](https://agent.wwkq.top/research/mcp-session/)

先读 [实现提示词](prompt.txt)，再对照 [protocol_map.py](protocol_map.py)。

在本目录用 Python 3.12+ 运行 `python3 protocol_map.py`。

预期最后一行输出

    AG-UI → A2A → MCP → AG-UI｜T9 补齐两台设备后通过

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
