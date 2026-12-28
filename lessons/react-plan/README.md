# ReAct 与 Plan-and-Execute

Agent 循环与编排 · [阅读笔记](https://agent.wwkq.top/kb/lesson/react-plan/) · [对应源码研究](https://agent.wwkq.top/research/agent-decisions/)

先读 [实现提示词](prompt.txt)，再对照 [decide.ts](decide.ts)。

在本目录用 Node.js 24 运行 `node decide.ts`。

预期最后一行输出

    读用户仓库 / 查当前失败分支
