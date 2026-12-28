# 用 pi 分析登录流程

先读上一级的 `steps.txt`。它描述完整工程的验收要求。本目录提供独立教学实现，固定 pi 0.84.4。Node.js 24 下在本目录执行以下命令。

![五次预设模型回复各触发零、一次、三次、一次和零次工具调用。第一轮被要求补证据，第三轮读三个文件，第五轮才通过读写回执检查。](docs/assets/five-turns.svg)

```sh
npm ci --ignore-scripts --no-audit --no-fund
npm run build
npm test
npm start
```

首次安装依赖需要 npm 软件源。测试和默认演示均不调用远程模型。`npm run build` 使用 TypeScript 做严格类型检查，运行入口由 tsx 加载。

1. 在 `src/scenario.ts` 查看预设的五次回复，第一轮故意提前结束。
2. 在 `src/agent-runner.ts` 看 pi 如何把 `FINAL_REJECTED` 交回模型。第三轮读三个文件，仍只算一轮。把其中两个请求改成相同编号，本轮的三个读取都会被拦下。
3. 阅读 `src/runtime.ts` 和 `src/pi-tools.ts`，对照 `toolCallId`、读取证据和错误回执。
4. 读回每次新建的 `run-*/artifacts/login-flow.md`，核对引用和 401 路径。程序只验证所需路径的读写回执，准确性还需人工对照。

`npm start` 使用单独生成的三段示意文本。要用已有的登录示例，只需将目标仓库路径作为参数传入。

```sh
npm start -- ../login_demo
```

脚本化模型的文件名和结论预先设定，只适用于与示例一致的目录结构。仓库是只读输入，产物只写入新建目录。示例限制路径、链接和文件类型，适用于已授权的静态练习目录。请勿用于不可信仓库或含敏感资料的项目。

可选的 `--gateway` 会把任务和工具返回的内容发送到已配置的模型网关。只有在明确获准的练习仓库中，配置好 `GATEWAY_BASE_URL` 和 `GATEWAY_API_KEY` 后再运行 `npm start -- ../login_demo --gateway`。网关需支持 `agent-default` 及工具调用。未验证真实模型效果。

`--gateway` 只更换模型，`src/main.ts` 仍把 `src/scenario.ts` 的 `loginSources` 传给 `reading` 作为必读文件。换成另一种目录结构时，请为该仓库单独列出相对路径并传给 `reading`。否则即使已经读对了新文件，程序也会一直要求补读旧路径。保留默认清单给脚本和测试使用。运行后再逐条核实报告里的文件、调用关系和失败分支。
