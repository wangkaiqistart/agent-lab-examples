# 读懂 MCP 配置与调用过程

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/mcp-config/) · [对应源码研究](https://agent.wwkq.top/research/mcp-session/)

先读 [实现提示词](prompt.txt)，再对照 [discover_tools.py](discover_tools.py)。

在本目录用 Python 3.12+ 运行 `python3 discover_tools.py`。

预期最后一行输出

    docs.search → search｜两个服务互不混淆｜错号拒绝

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
