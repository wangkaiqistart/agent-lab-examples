# Agent Lab Examples

学习 Agent 时，我会先预测程序下一步做什么，再看实际的消息、调用次数和写入记录。这里有两种走法。

- **跟着文章动手**　从 [练习目录](lessons/README.md) 找到本篇。先读 `prompt.txt` 自己写，再运行单文件参考实现。有 `steps.txt` 时可以继续做分步任务，`example/` 里另有独立工程。
- **带着问题读源码**　从下方索引进入研究实验。每个目录包含复现说明、一份独立实现提示词、测试和可改的条件。研究代码与同名文章练习可能使用不同样本。

习惯先跑程序，可以从 [工具回填](first-loop/) 开始，再跟 [工单分流](lessons/model-harness/example/)、[按日查单](tool-call-gate/) 和 [pi 循环](loop-stop/pi/) 走一遍。最后用 [SQLite 恢复审批](interrupt-resume/) 和 [新旧版本配对](paired-eval/) 核对交付。

![跟笔记练习时从 lessons 进入本篇目录，先读提示词再运行单文件。研究源码时从仓库根目录选择对应实验，按各自说明核对输出和测试。](docs/assets/learning-paths.svg)

[知识库](https://agent.wwkq.top/kb/) · [源码研究](https://agent.wwkq.top/research/) · [在 Codespaces 中打开](https://codespaces.new/wangkaiqistart/agent-lab-examples)

## 从一个只用标准库的实验开始

```sh
cd first-loop
python3 replay_loop.py
python3 -m unittest discover -v
cd ..
```

固定回复先请求工具，再读回结果。把返回值改掉，检查下一轮输入是否一起改变。所有默认命令都不需要模型账号，不调用付费服务。

## 跨章练习 · 一张运输回单如何交给人工复核

先读[工具授权](tool-call-gate/)和[重复申请](refund-approval/)，再进 [TMS 回单复核](evidence-fields/)。运行 `python receipt.py`，把一张运单从缺少证据跟到人工确认。试着同时提交两次，再重开数据库数复核单。这里用本地标注练习判断和交接，不接入真实运输系统。

## 准备环境和运行回归

Python 3.12 用于研究实验。单文件练习另用 Bash 和 Node.js 24，后者可直接运行这里的 TypeScript。pi 工程按各目录的锁文件执行 npm ci。首次安装依赖需要联网，默认实验使用本地数据。

如要对接自己的模型，先读 [可选配置与费用说明](first-loop/ONLINE.md)。只在命令行环境中提供必要配置。预设响应、虚拟时钟和固定订单只验证程序路径，不代表在线模型表现或真实业务结果。

在 macOS 或 Linux 仓库根目录执行。使用 Codespaces 时，容器初始化已安装依赖，可以从列出实验开始。

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python verify.py --list
python verify.py --focus
python verify.py
python guide.py --check
python verify_lessons.py
```

`verify.py` 覆盖 50 个研究实验、495 项测试。只跑指定实验可以用 `python verify.py tool-call-gate refund-approval`。验证程序逐目录启动新进程，对照演示输出与测试收集数，检查阅读说明中的定义。扩展练习另跑入口、核对关键输出，不计作新增测试。部分实验会运行受控子进程或绑定本机临时端口。容器和在线对照另行选择。

加上 `--focus` 可跳过演示，每个目录只执行一项关键测试。例如 `python verify.py --focus refund-approval` 会核对并发提交后实际受理了几次。各目录 README 都有独立命令和断言链接。这些测试已经包含在总数中。

`verify_lessons.py` 在独立临时目录运行每份练习。只运行一篇可用 `python verify_lessons.py model-harness`。Python 先用普通模式，再加 `-O` 复跑，两次都核对退出码和末行。扩展工程按各自的 README 安装依赖并单独验收。

调试时保留普通模式。`-O` 会删掉 `assert` 语句，连写在里面的函数调用也会跳过。限流和用量结算等练习用标准库 `unittest.TestCase` 检查实际请求和账本，两种模式都会执行这些检查。

另有独立的容器检查，见 [GitHub Actions](.github/workflows/examples.yml)。在临时环境启动 [Mini Chat](mini-chat/SERVICE.md) 与[草稿服务](draft-store/SERVICE.md)，核对 SSE 分帧、版本冲突、缓存中断以及重启后读回。另在 [Compose 练习](lessons/compose/) 核对同一请求号的重试与删除。容器检查需要下载镜像，不计入上述离线测试。

## 从问题进入源码

### 模型与调用

| 问题与运行说明 | 笔记 | 源码 | 测试 |
| --- | --- | --- | ---: |
| [工具结果如何进入下一轮？](first-loop/) | [第一个 Agent 循环](https://agent.wwkq.top/kb/lesson/first-loop/) | [`replay_loop.py`](first-loop/replay_loop.py) | 11 |
| [模型调用如何变成可控 Harness？](model-harness/) | [模型调用与 Harness 基础](https://agent.wwkq.top/kb/lesson/model-harness/) | [`harness.py`](model-harness/harness.py) | 15 |
| [断线重连，模型会再跑一次吗？](streaming-run/) | [Streaming 流式输出](https://agent.wwkq.top/kb/lesson/streaming-run/) | [`app.py`](streaming-run/app.py) | 21 |
| [Prompt 如何成为可测试的行为契约？](prompt-contract/) | [Prompt 提示词设计](https://agent.wwkq.top/kb/lesson/prompt-contract/) | [`prompt.py`](prompt-contract/prompt.py) | 10 |
| [决策没通过校验，工具会执行吗？](structured-repair/) | [结构化输出与自动修复](https://agent.wwkq.top/kb/lesson/structured-repair/) | [`decision.py`](structured-repair/decision.py) | 9 |
| [上游超时后，哪一个字开始不能换模型？](gateway-fallback/) | [大模型网关（LLM Gateway）](https://agent.wwkq.top/kb/lesson/gateway-fallback/) | [`gateway.py`](gateway-fallback/gateway.py) | 12 |
| [同一条模型路由怎么兼容两种请求？](model-service/) | [LLM 统一模型调用服务](https://agent.wwkq.top/kb/lesson/model-service/) | [`service.py`](model-service/service.py) | 15 |
| [每步都没有超过上限，为什么总输出还是超了？](output-budget/) | [单步输出上限与累计用量](https://agent.wwkq.top/kb/topics/output-budget/) | [`budget.py`](output-budget/budget.py) | 7 |

### 工具与权限

| 问题与运行说明 | 笔记 | 源码 | 测试 |
| --- | --- | --- | ---: |
| [Tool Call 到 handler 之间，程序检查了什么？](tool-call-gate/) | [Function Calling 与 Tool Use](https://agent.wwkq.top/kb/lesson/tool-call-gate/) | [`tool_runtime.py`](tool-call-gate/tool_runtime.py) | 39 |
| [换了工具版本，旧请求会执行哪一份定义？](tool-snapshot/) | [Tool Runtime](https://agent.wwkq.top/kb/lesson/tool-snapshot/) | [`registry.py`](tool-snapshot/registry.py) | 6 |
| [调用没成功，订单服务收到请求了吗？](mcp-session/) | [MCP 协议](https://agent.wwkq.top/kb/lesson/mcp-session/) | [`host.py`](mcp-session/host.py) | 10 |
| [批了 30 元，为什么 300 元仍然会被拒绝？](refund-approval/) | [工具治理与权限](https://agent.wwkq.top/kb/lesson/refund-approval/) | [`approval.py`](refund-approval/approval.py) | 9 |
| [调用已超时，工具为什么还在运行？](cancellation/) | [工具基础设施](https://agent.wwkq.top/kb/lesson/cancellation/) | [`deadline.py`](cancellation/deadline.py) | 9 |
| [插件卸载报错后，注册表里还剩什么？](plugin-lifecycle/) | [Harness 插件的注册与卸载](https://agent.wwkq.top/kb/lesson/plugin-lifecycle/) | [`plugins.py`](plugin-lifecycle/plugins.py) | 4 |
| [重新加购算重试还是改量，旧确认还能用吗？](cart-confirm/) | [电商 Agent 的加购与结算确认](https://agent.wwkq.top/kb/topics/cart-confirm/) | [`cart.py`](cart-confirm/cart.py) | 6 |

### 编排与恢复

| 问题与运行说明 | 笔记 | 源码 | 测试 |
| --- | --- | --- | ---: |
| [模型说完成时，程序还要查什么？](loop-stop/) | [从 Tool Agent 到 Agent Loop](https://agent.wwkq.top/kb/lesson/loop-stop/) | [`guard.py`](loop-stop/guard.py) | 5 |
| [修改了计划，旧证据还能用吗？](planning/) | [Planning 与任务拆解](https://agent.wwkq.top/kb/lesson/planning/) | [`plan.py`](planning/plan.py) | 6 |
| [写入已完成，重启后还要再写一次吗？](resume-write/) | [状态机与 Checkpoint](https://agent.wwkq.top/kb/lesson/resume-write/) | [`resume_write.py`](resume-write/resume_write.py) | 11 |
| [测试通过了，报告就可以交付吗？](workspace/) | [Sandbox 执行边界](https://agent.wwkq.top/kb/lesson/workspace/) | [`workspace.py`](workspace/workspace.py) | 6 |
| [第一次通过，第二次取消，能不能写验证通过？](acceptance-gate/) | [Agent Harness 如何验证一次代码修改](https://agent.wwkq.top/kb/lesson/acceptance-gate/) | [`evidence.py`](acceptance-gate/evidence.py) | 5 |
| [双人审批中，后一次通过能否覆盖前一次拒绝？](interrupt-resume/) | [LangGraph 与 Agent 编排](https://agent.wwkq.top/kb/lesson/interrupt-resume/) | [`release_graph.py`](interrupt-resume/release_graph.py) | 6 |
| [报告写出来了，为什么仍然漏了一条 TODO？](code-eval/) | [Codebase Agent 如何交付一次仓库任务](https://agent.wwkq.top/kb/lesson/code-eval/) | [`audit.py`](code-eval/audit.py) | 14 |
| [浏览器补到了最后一条事件，就代表没有漏消息吗？](replay-window/) | [DeerFlow 的研究流程与断线恢复](https://agent.wwkq.top/kb/topics/replay-window/) | [`window.py`](replay-window/window.py) | 5 |

### 上下文与检索

| 问题与运行说明 | 笔记 | 源码 | 测试 |
| --- | --- | --- | ---: |
| [窗口缩小时，哪一条失败证据不能被裁掉？](context-pack/) | [Context Engineering · 上下文工程](https://agent.wwkq.top/kb/lesson/context-pack/) | [`packing.py`](context-pack/packing.py) | 8 |
| [工具执行成功，就能在任务便签上打勾吗？](working-memory/) | [Working Memory 与任务上下文](https://agent.wwkq.top/kb/lesson/working-memory/) | [`memory.py`](working-memory/memory.py) | 9 |
| [同一句项目约定，什么时候必须重新核实？](memory-scope/) | [长期记忆与跨会话复用](https://agent.wwkq.top/kb/lesson/memory-scope/) | [`recall.py`](memory-scope/recall.py) | 5 |
| [两路召回都排第二，为什么融合后能排第一？](retrieval-rank/) | [RAG 检索与重排](https://agent.wwkq.top/kb/lesson/retrieval-rank/) | [`rank.py`](retrieval-rank/rank.py) | 7 |
| [窗口缩小后，引用还指向原来的证据吗？](citation-budget/) | [RAG 检索与重排](https://agent.wwkq.top/kb/lesson/retrieval-rank/) | [`citation_budget.py`](citation-budget/citation_budget.py) | 11 |
| [修改一份规则，哪些页面要重新核对？](wiki-impact/) | [LLM Wiki 与知识资产治理](https://agent.wwkq.top/kb/lesson/wiki-impact/) | [`impact.py`](wiki-impact/impact.py) | 4 |
| [给混合检索加上类型限制，为什么第一名还是文档？](hybrid-search/) | [给 Codebase Agent 接入记忆与检索](https://agent.wwkq.top/kb/lesson/hybrid-search/) | [`search.py`](hybrid-search/search.py) | 11 |

### 协作与评测

| 问题与运行说明 | 笔记 | 源码 | 测试 |
| --- | --- | --- | ---: |
| [订单查询拆给两个人审查，哪些结论能由程序先给出？](delegation/) | [Multi-Agent 与 Subagent](https://agent.wwkq.top/kb/lesson/delegation/) | [`orders.py`](delegation/orders.py) | 4 |
| [几份子任务报告能合成一个结论吗？](review-merge/) | [子任务委托与结果验收](https://agent.wwkq.top/kb/lesson/review-merge/) | [`review_merge.py`](review-merge/review_merge.py) | 12 |
| [看到一次读取 SKILL.md，能证明方法被执行了吗？](skill-trace/) | [Skill 系统与按需加载](https://agent.wwkq.top/kb/lesson/skill-trace/) | [`inspect_skill.py`](skill-trace/inspect_skill.py) | 6 |
| [一次通过和每次通过，分别要看哪个数？](trial-metrics/) | [Agent Eval 与 Trace](https://agent.wwkq.top/kb/lesson/trial-metrics/) | [`trials.py`](trial-metrics/trials.py) | 7 |
| [两个版本都过了三分之二，能直接换新版吗？](paired-eval/) | [Eval Lab 评测工作台](https://agent.wwkq.top/kb/lesson/paired-eval/) | [`compare.py`](paired-eval/compare.py) | 8 |

### 部署与观测

| 问题与运行说明 | 笔记 | 源码 | 测试 |
| --- | --- | --- | ---: |
| [吞吐更高，为什么不一定能再加并发？](inference-latency/) | [模型服务与推理部署](https://agent.wwkq.top/kb/lesson/inference-latency/) | [`latency.py`](inference-latency/latency.py) | 8 |
| [缓存命中了，为什么还会读三次正文？](cache-layers/) | [性能与成本优化](https://agent.wwkq.top/kb/lesson/cache-layers/) | [`cache.py`](cache-layers/cache.py) | 5 |
| [检索返回了现行政策，回答为什么仍然用错折扣？](policy-replay/) | [Agent 可观测性与回放](https://agent.wwkq.top/kb/lesson/policy-replay/) | [`replay.py`](policy-replay/replay.py) | 6 |
| [错误率超过阈值，为何到下一分钟仍未告警？](monitoring/) | [Agent 监控与告警](https://agent.wwkq.top/kb/lesson/monitoring/) | [`metrics.py`](monitoring/metrics.py) | 9 |
| [路由已经回滚，为什么还有请求返回新格式？](canary-release/) | [版本管理、灰度与回滚](https://agent.wwkq.top/kb/lesson/canary-release/) | [`release.py`](canary-release/release.py) | 6 |
| [一次重试和一次重复上报怎么算费用？](usage-ledger/) | [生产级 Agent 平台](https://agent.wwkq.top/kb/lesson/platform-replay/) | [`usage_ledger.py`](usage-ledger/usage_ledger.py) | 10 |
| [平台显示回放一致，为什么答案仍然错了？](platform-replay/) | [生产级 Agent 平台](https://agent.wwkq.top/kb/lesson/platform-replay/) | [`run.py`](platform-replay/run.py) | 6 |

### 基础与应用

| 问题与运行说明 | 笔记 | 源码 | 测试 |
| --- | --- | --- | ---: |
| [一批聊天消息，怎样从输入检查走到并发查询？](python-basics/) | [Python 语言快速上手](https://agent.wwkq.top/kb/primer/chat-messages/) | [`basics.py`](python-basics/basics.py) | 12 |
| [测试进程已经失败，为什么流水线还显示成功？](shell-status/) | [Shell 路径、管道与退出码](https://agent.wwkq.top/kb/primer/shell-exit/) | [`pipeline.py`](shell-status/pipeline.py) | 6 |
| [同一份回答，流式和普通接口能对得上吗？](mini-chat/) | [用 FastAPI 搭建 CRUD 服务](https://agent.wwkq.top/kb/primer/fastapi/) | [`app.py`](mini-chat/app.py) | 22 |
| [两个人都从旧草稿开始编辑，谁能保存？](draft-store/) | [用数据库保存事实，用缓存加速读取](https://agent.wwkq.top/kb/primer/persistence/) | [`storage.py`](draft-store/storage.py) | 23 |
| [单个 Token 只用两个专家，为什么还要准备八个专家的权重？](model-math/) | [Token、上下文与模型选择](https://agent.wwkq.top/kb/primer/context-window/) | [`numbers_demo.py`](model-math/numbers_demo.py) | 14 |
| [两次回答一模一样，怎样看出有一次漏发了上下文？](chat-history/) | [用 Python 完成一次对话请求](https://agent.wwkq.top/kb/primer/chat-request/) | [`chat.py`](chat-history/chat.py) | 5 |
| [什么时候该继续查，什么时候应该把问题交回用户？](agent-decisions/) | [智能体发展简史](https://agent.wwkq.top/kb/primer/rule-agent/) | [`decisions.py`](agent-decisions/decisions.py) | 11 |
| [照片、口述和视频各有一个数量，能直接写入实收吗？](evidence-fields/) | [把图片、声音和视频变成可核对的记录](https://agent.wwkq.top/kb/primer/multimodal/) | [`observations.py`](evidence-fields/observations.py) | 19 |

## 维护示例

`lessons/` 与对应文章下载包同源。更新练习时，在知识库运行 `python3 scripts/examples.py --export-lessons 新目录`，核对导出差异后同步。不要把本机环境、缓存或运行产物带进来。

新增主题使用含义明确的英文目录名。放入完整实现、测试与必要的最小输入，固定默认行为，保留失败路径和已知边界。目录中只放可公开的文件。

在 [catalog.json](catalog.json) 登记阅读准备、入口、观察点、运行输出与测试数量。`focus` 指向一个可独立运行的测试函数，类方法写作 `类名.方法名`。在函数文档字符串中先写问题，空一行后说明输入、预期和失败条件。

核实预期后执行 `python guide.py` 更新说明，运行 `python verify.py`、`python verify.py --focus` 和 `python guide.py --check`。参考测试的通过记录只属于被运行的版本，改写实现后请重新验收。
