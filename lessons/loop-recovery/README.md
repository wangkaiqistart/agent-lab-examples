# 任务中断与恢复

Agent 循环与编排 · [阅读笔记](https://agent.wwkq.top/kb/lesson/loop-recovery/) · [对应源码研究](https://agent.wwkq.top/research/resume-write/)

先读 [实现提示词](prompt.txt)，再对照 [resume.ts](resume.ts)。

在本目录用 Node.js 24 运行 `node resume.ts`。

预期最后一行输出

    补记完成，写入仍为 1 次
