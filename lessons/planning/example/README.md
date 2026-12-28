# 在 pi 循环中验证一次计划修订

先看上一级 `steps.txt` 的计划存储和 Hook 接入要求。本目录用固定的会话过期任务跑通主线。使用 Node.js 24、pi 0.84.4，在本目录执行以下命令。

```sh
npm ci --ignore-scripts --no-audit --no-fund
npm run build
npm test
npm start
```

首次安装需要 npm 软件源。`npm run build` 做严格类型检查。测试和默认演示使用脚本化模型，运行中无需密钥或远端服务。

- `src/scenario.ts` 预设了初始计划与修订请求。计划从 v1 变到 v2 时，源码仍是 r0。
- `src/plan-store.ts` 检查依赖、证据和修订版本。把修订后的依赖连回自己，测试应当看到整笔修订回滚。
- `src/planning.ts` 在执行前检查步骤，在成功执行后绑定证据。`src/agent-runner.ts` 仍调用 pi 的 `runAgentLoop`。调用编号在同一 Run 内必须唯一。空白或重复的编号会使本批全部停止，计划不变。
- `src/workspace.ts` 每次只在新目录生成一处边界缺陷。复现用例先失败，处理函数只允许把 `<=` 换成 `<`，不能接收任意代码或命令。目标、边界和回归测试分别在子进程中运行。
- `run-*/artifacts/login-fix.md` 是本次报告。默认脚本在只通过目标测试时尝试提前交付，`FINAL_REJECTED` 列出剩余缺项。补齐后第 18 轮返回 `COMPLETED`。

为专注于规则验证，计划工具只开放一个任务模板和一种修订，证据留在内存。计划修订由预设回复触发，未验证在线模型、自主规划、跨进程恢复或任意仓库修改。
