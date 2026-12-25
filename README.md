# Agent Lab Examples

从一次工具回填到发布回放，按问题选择可独立运行的 Python 实验。先运行，再读输入、执行记录与断言。每个目录都附有一个可以改变的条件，用来检验你的判断。

[知识库](https://agent.wwkq.top/kb/) · [源码研究](https://agent.wwkq.top/research/) · [在 Codespaces 中打开](https://codespaces.new/wangkaiqistart/agent-lab-examples)

## 从一个只用标准库的实验开始

```sh
cd first-loop
python3 replay_loop.py
python3 -m unittest discover -v
cd ..
```

固定回复先请求工具，再读回结果。把返回值改掉，检查下一轮输入是否一起改变。所有默认命令都不需要模型账号，不调用付费服务。

## 验证整个仓库

在 macOS 或 Linux 仓库根目录执行。使用 Codespaces 时，容器初始化已安装依赖，可以从列出实验开始。

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python verify.py --list
python verify.py --focus
python verify.py
```

共 50 个实验、316 项测试。只跑指定实验可以用 `python verify.py tool-call-gate refund-approval`。验证程序逐目录启动新进程，对照演示输出与测试收集数，检查阅读说明中的定义。部分实验会运行受控子进程或绑定本机临时端口。容器和在线对照另行选择。

加上 `--focus` 可跳过演示，每个目录只执行一项关键测试。例如 `python verify.py --focus refund-approval` 会核对并发提交后实际受理了几次。各目录 README 都有独立命令和断言链接。这些测试已经包含在总数中。

另有独立的容器检查，见 [GitHub Actions](.github/workflows/examples.yml)。在临时环境启动 [Mini Chat](mini-chat/SERVICE.md) 与[草稿服务](draft-store/SERVICE.md)，核对 SSE 分帧、版本冲突、缓存中断以及重启后读回。容器检查需要下载镜像，不计入上述离线测试。

## 从问题进入源码

### 模型与调用

| 问题 | 阅读入口 | 测试 |
| --- | --- | ---: |
| [工具结果如何进入下一轮？](first-loop/) | [`first-loop/replay_loop.py`](first-loop/replay_loop.py) | 5 |
| [模型调用如何变成可控 Harness？](model-harness/) | [`model-harness/harness.py`](model-harness/harness.py) | 12 |
| [断线重连，模型会再跑一次吗？](streaming-run/) | [`streaming-run/app.py`](streaming-run/app.py) | 11 |
| [Prompt 如何成为可测试的行为契约？](prompt-contract/) | [`prompt-contract/prompt.py`](prompt-contract/prompt.py) | 6 |
| [决策没通过校验，工具会执行吗？](structured-repair/) | [`structured-repair/decision.py`](structured-repair/decision.py) | 8 |
| [上游超时后，哪一个字开始不能换模型？](gateway-fallback/) | [`gateway-fallback/gateway.py`](gateway-fallback/gateway.py) | 9 |
| [同一条模型路由怎么兼容两种请求？](model-service/) | [`model-service/service.py`](model-service/service.py) | 9 |
| [每步都没有超过上限，为什么总输出还是超了？](output-budget/) | [`output-budget/budget.py`](output-budget/budget.py) | 4 |

### 工具与权限

| 问题 | 阅读入口 | 测试 |
| --- | --- | ---: |
| [Tool Call 到 handler 之间，程序检查了什么？](tool-call-gate/) | [`tool-call-gate/tool_runtime.py`](tool-call-gate/tool_runtime.py) | 39 |
| [换了工具版本，旧请求会执行哪一份定义？](tool-snapshot/) | [`tool-snapshot/registry.py`](tool-snapshot/registry.py) | 3 |
| [调用没成功，订单服务收到请求了吗？](mcp-session/) | [`mcp-session/host.py`](mcp-session/host.py) | 3 |
| [批了 30 元，为什么 300 元仍然会被拒绝？](refund-approval/) | [`refund-approval/approval.py`](refund-approval/approval.py) | 7 |
| [调用已超时，工具为什么还在运行？](cancellation/) | [`cancellation/deadline.py`](cancellation/deadline.py) | 3 |
| [插件卸载报错后，注册表里还剩什么？](plugin-lifecycle/) | [`plugin-lifecycle/plugins.py`](plugin-lifecycle/plugins.py) | 3 |
| [重新加购算重试还是改量，旧确认还能用吗？](cart-confirm/) | [`cart-confirm/cart.py`](cart-confirm/cart.py) | 4 |

### 编排与恢复

| 问题 | 阅读入口 | 测试 |
| --- | --- | ---: |
| [模型说完成时，程序还要查什么？](loop-stop/) | [`loop-stop/guard.py`](loop-stop/guard.py) | 4 |
| [修改了计划，旧证据还能用吗？](planning/) | [`planning/plan.py`](planning/plan.py) | 4 |
| [写入已完成，重启后还要再写一次吗？](resume-write/) | [`resume-write/resume_write.py`](resume-write/resume_write.py) | 9 |
| [测试通过了，报告就可以交付吗？](workspace/) | [`workspace/workspace.py`](workspace/workspace.py) | 4 |
| [第一次通过，第二次取消，能不能写验证通过？](acceptance-gate/) | [`acceptance-gate/evidence.py`](acceptance-gate/evidence.py) | 4 |
| [双人审批中，后一次通过能否覆盖前一次拒绝？](interrupt-resume/) | [`interrupt-resume/release_graph.py`](interrupt-resume/release_graph.py) | 5 |
| [报告写出来了，为什么仍然漏了一条 TODO？](code-eval/) | [`code-eval/audit.py`](code-eval/audit.py) | 5 |
| [浏览器补到了最后一条事件，就代表没有漏消息吗？](replay-window/) | [`replay-window/window.py`](replay-window/window.py) | 3 |

### 上下文与检索

| 问题 | 阅读入口 | 测试 |
| --- | --- | ---: |
| [窗口缩小时，哪一条失败证据不能被裁掉？](context-pack/) | [`context-pack/packing.py`](context-pack/packing.py) | 5 |
| [工具执行成功，就能在任务便签上打勾吗？](working-memory/) | [`working-memory/memory.py`](working-memory/memory.py) | 5 |
| [同一句项目约定，什么时候必须重新核实？](memory-scope/) | [`memory-scope/recall.py`](memory-scope/recall.py) | 4 |
| [两路召回都排第二，为什么融合后能排第一？](retrieval-rank/) | [`retrieval-rank/rank.py`](retrieval-rank/rank.py) | 5 |
| [窗口缩小后，引用还指向原来的证据吗？](citation-budget/) | [`citation-budget/citation_budget.py`](citation-budget/citation_budget.py) | 9 |
| [修改一份规则，哪些页面要重新核对？](wiki-impact/) | [`wiki-impact/impact.py`](wiki-impact/impact.py) | 4 |
| [给混合检索加上类型限制，为什么第一名还是文档？](hybrid-search/) | [`hybrid-search/search.py`](hybrid-search/search.py) | 4 |

### 协作与评测

| 问题 | 阅读入口 | 测试 |
| --- | --- | ---: |
| [订单查询拆给两个人审查，哪些结论能由程序先给出？](delegation/) | [`delegation/orders.py`](delegation/orders.py) | 3 |
| [几份子任务报告能合成一个结论吗？](review-merge/) | [`review-merge/review_merge.py`](review-merge/review_merge.py) | 10 |
| [看到一次读取 SKILL.md，能证明方法被执行了吗？](skill-trace/) | [`skill-trace/inspect_skill.py`](skill-trace/inspect_skill.py) | 4 |
| [一次通过和每次通过，分别要看哪个数？](trial-metrics/) | [`trial-metrics/trials.py`](trial-metrics/trials.py) | 4 |
| [两个版本都过了三分之二，能直接换新版吗？](paired-eval/) | [`paired-eval/compare.py`](paired-eval/compare.py) | 5 |

### 部署与观测

| 问题 | 阅读入口 | 测试 |
| --- | --- | ---: |
| [吞吐更高，为什么不一定能再加并发？](inference-latency/) | [`inference-latency/latency.py`](inference-latency/latency.py) | 4 |
| [缓存命中了，为什么还会读三次正文？](cache-layers/) | [`cache-layers/cache.py`](cache-layers/cache.py) | 4 |
| [检索返回了现行政策，回答为什么仍然用错折扣？](policy-replay/) | [`policy-replay/replay.py`](policy-replay/replay.py) | 3 |
| [错误率超过阈值，为何到下一分钟仍未告警？](monitoring/) | [`monitoring/metrics.py`](monitoring/metrics.py) | 4 |
| [路由已经回滚，为什么还有请求返回新格式？](canary-release/) | [`canary-release/release.py`](canary-release/release.py) | 3 |
| [一次重试和一次重复上报怎么算费用？](usage-ledger/) | [`usage-ledger/usage_ledger.py`](usage-ledger/usage_ledger.py) | 9 |
| [平台显示回放一致，为什么答案仍然错了？](platform-replay/) | [`platform-replay/run.py`](platform-replay/run.py) | 4 |

### 基础与应用

| 问题 | 阅读入口 | 测试 |
| --- | --- | ---: |
| [一批聊天消息，怎样从输入检查走到并发查询？](python-basics/) | [`python-basics/basics.py`](python-basics/basics.py) | 5 |
| [测试进程已经失败，为什么流水线还显示成功？](shell-status/) | [`shell-status/pipeline.py`](shell-status/pipeline.py) | 3 |
| [同一份回答，流式和普通接口能对得上吗？](mini-chat/) | [`mini-chat/app.py`](mini-chat/app.py) | 19 |
| [两个人都从旧草稿开始编辑，谁能保存？](draft-store/) | [`draft-store/storage.py`](draft-store/storage.py) | 16 |
| [单个 Token 只用两个专家，为什么还要准备八个专家的权重？](model-math/) | [`model-math/numbers_demo.py`](model-math/numbers_demo.py) | 4 |
| [两次回答一模一样，怎样看出有一次漏发了上下文？](chat-history/) | [`chat-history/chat.py`](chat-history/chat.py) | 3 |
| [什么时候该继续查，什么时候应该把问题交回用户？](agent-decisions/) | [`agent-decisions/decisions.py`](agent-decisions/decisions.py) | 3 |
| [照片、口述和视频各有一个数量，能直接写入实收吗？](evidence-fields/) | [`evidence-fields/observations.py`](evidence-fields/observations.py) | 6 |

## 维护示例

新增主题使用含义明确的英文目录名。放入完整实现、测试与必要的最小输入，固定默认行为，保留失败路径和已知边界。目录中只放可公开的文件。

在 [catalog.json](catalog.json) 登记入口、观察点、运行输出与测试数量。`focus` 指向一个可独立运行的测试函数，类方法写作 `类名.方法名`。在函数文档字符串中先写问题，空一行后说明输入、预期和失败条件。

核实预期后执行 `python guide.py` 更新说明，运行 `python verify.py`、`python verify.py --focus` 和 `python guide.py --check`。参考测试的通过记录只属于被运行的版本，改写实现后请重新验收。
