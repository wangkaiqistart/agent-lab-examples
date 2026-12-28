# Planning 与任务拆解

Agent 循环与编排 · [阅读笔记](https://agent.wwkq.top/kb/lesson/planning/) · [对应源码研究](https://agent.wwkq.top/research/planning/)

先读 [实现提示词](prompt.txt)，再对照 [plan.ts](plan.ts)。

在本目录用 Node.js 24 运行 `node plan.ts`。

预期最后一行输出

    拒绝跳步和旧证据，复测后待办为 0

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

[配套工程的启动方式与测试说明](example/README.md)

## 配套工程

在 `example/` 目录中操作。

- `example/package.json`
- `example/package-lock.json`
- `example/tsconfig.json`
- `example/src/model.ts`
- `example/src/agent-runner.ts`
- `example/src/loop-guard.ts`
- `example/README.md`
- `example/src/main.ts`
- `example/src/scenario.ts`
- `example/src/plan-store.ts`
- `example/src/planning.ts`
- `example/src/workspace.ts`
- `example/tests/plan-store.test.ts`
- `example/tests/agent-runner.test.ts`
