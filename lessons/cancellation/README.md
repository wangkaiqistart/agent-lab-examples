# 工具基础设施

工具调用与 MCP · [阅读笔记](https://agent.wwkq.top/kb/lesson/cancellation/) · [对应源码研究](https://agent.wwkq.top/research/cancellation/)

先读 [实现提示词](prompt.txt)，再对照 [deadline.ts](deadline.ts)。

在本目录用 Node.js 24 运行 `node deadline.ts`。

预期最后一行输出

    UNKNOWN → 核对到 1 次写入

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
