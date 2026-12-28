# 状态机与 Checkpoint

Agent 循环与编排 · [阅读笔记](https://agent.wwkq.top/kb/lesson/resume-write/) · [对应源码研究](https://agent.wwkq.top/research/resume-write/)

先读 [实现提示词](prompt.txt)，再对照 [checkpoint.ts](checkpoint.ts)。

在本目录用 Node.js 24 运行 `node checkpoint.ts`。

预期最后一行输出

    等待审批 → 版本冲突 → 写入一次 → 复用回执

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
