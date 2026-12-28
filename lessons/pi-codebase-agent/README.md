# 用 pi 实现 Codebase Agent

Agent 循环与编排 · [阅读笔记](https://agent.wwkq.top/kb/lesson/pi-codebase-agent/) · [对应源码研究](https://agent.wwkq.top/research/loop-stop/)

先读 [实现提示词](prompt.txt)，再对照 [assemble.ts](assemble.ts)。

在本目录用 Node.js 24 运行 `node assemble.ts`。

预期最后一行输出

    补充 1 次，生成 登录路由 → 密码错误返回 401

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
- `example/docs/assets/five-turns.svg`
- `example/src/run-context.ts`
- `example/src/runtime.ts`
- `example/src/pi-tools.ts`
- `example/src/sample.ts`
- `example/tests/agent.test.ts`
