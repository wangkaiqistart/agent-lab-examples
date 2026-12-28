# 从 Tool Agent 到 Agent Loop

Agent 循环与编排 · [阅读笔记](https://agent.wwkq.top/kb/lesson/loop-stop/) · [对应源码研究](https://agent.wwkq.top/research/loop-stop/)

先读 [实现提示词](prompt.txt)，再对照 [turns.ts](turns.ts)。

在本目录用 Node.js 24 运行 `node turns.ts`。

预期最后一行输出

    1 次 Run，2 轮，2 次工具执行
