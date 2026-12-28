# Codebase Agent 如何交付一次仓库任务

Agent 循环与编排 · [阅读笔记](https://agent.wwkq.top/kb/lesson/code-eval/) · [对应源码研究](https://agent.wwkq.top/research/code-eval/)

先读 [实现提示词](prompt.txt)，再对照 [tasks.ts](tasks.ts)。

运行 `node tasks.ts`

预期最后一行输出

    两种任务通过，四份不合格交付被拦截

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
