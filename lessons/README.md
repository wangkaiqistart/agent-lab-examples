# 离线练习与代码实现提示词

打开对应笔记的目录，按 README.md 中的命令运行。单文件练习使用 Python 3.12+、Node.js 24 或 Bash，无需模型密钥。

1. 先读 `prompt.txt`，自己实现或交给编码助手，预测正确和错误输入的结果。
2. 对照本篇程序和预期输出，改一个条件再运行，检查断言能否发现变化。
3. 有 `steps.txt` 的笔记可继续分步练习。有 `example/` 的笔记另附配套实现和说明。

Python 请用普通模式验收。`-O` 或 `PYTHONOPTIMIZE=1` 会跳过 `assert`。示例中的 `test.assertEqual(实际值, 预期值)` 来自标准库 `unittest`，两种模式都会执行。

分步任务可能依赖已有工程、授权或外部服务。先确认工作目录、输入和允许执行的操作。

## Python 应用开发

- [Python 语言快速上手](chat-messages/README.md)
- [异常传播、清理与重试](exception-retry/README.md)
- [Shell 路径、管道与退出码](shell-exit/README.md)
- [用 asyncio 并发等待外部服务](asyncio/README.md)
- [Pydantic 数据建模](pydantic/README.md)
- [用 FastAPI 搭建 CRUD 服务](fastapi/README.md)
- [Python 工程工具链](dependencies/README.md)

## HTTP 与数据服务

- [从 HTTP 报文读懂一次请求](http-request/README.md)
- [凭据、资源权限与浏览器跨域](cors/README.md)
- [用数据库保存事实，用缓存加速读取](persistence/README.md)
- [SSE 分帧与流式响应](sse/README.md)

## 容器与服务运维

- [镜像、容器与 Dockerfile](dockerfile/README.md)
- [用 Compose 编排服务与依赖](compose/README.md)
- [用日志、配置和探针定位故障](diagnostics/README.md)

## 模型与 Agent 基础

- [Token、上下文与模型选择](context-window/README.md)
- [Transformer 与自注意力](self-attention/README.md)
- [稠密模型与混合专家模型](mixture-of-experts/README.md)
- [预训练、监督微调与强化学习](training/README.md)
- [用 Python 完成一次对话请求](chat-request/README.md)
- [把任务规则写进 Prompt](prompt-rules/README.md)
- [推理提示与可验证的答案](reasoning/README.md)
- [智能体发展简史](rule-agent/README.md)
- [什么是 AI Agent？](task-agent/README.md)
- [LLM、上下文与工具如何配合](tool-context/README.md)
- [按任务选择五种 Agent 设计模式](design-patterns/README.md)
- [Agent 自主性的五个层级](autonomy/README.md)
- [用消息角色串起一轮工具调用](tool-messages/README.md)
- [上下文工程与提示词工程](context-design/README.md)
- [从 Prompt 到 Graph 定位故障](graph-debug/README.md)
- [会话、用户和项目记忆](memory-scopes/README.md)
- [RAG 的分块、向量化、检索与生成](rag-basics/README.md)
- [让 Agent 根据证据调整检索](adaptive-retrieval/README.md)
- [工具的用途、接入方式与风险](tool-risks/README.md)
- [读懂 MCP 配置与调用过程](mcp-config/README.md)
- [MCP、A2A 与 AG-UI 的分工](protocols/README.md)
- [Coding Agent 的代码理解、修改与验证](coding-agent/README.md)
- [把图片、声音和视频变成可核对的记录](multimodal/README.md)
- [低代码与全代码的选择](low-code/README.md)
- [黄金集、评测指标与模型裁判](golden-set/README.md)

## 聊天服务项目

- [搭建可测试的流式聊天 API](streaming-chat/README.md)

## 模型调用与网关

- [第一个 Agent 循环](first-loop/README.md)
- [模型调用与 Harness 基础](model-harness/README.md)
- [Streaming 流式输出](streaming-run/README.md)
- [Prompt 提示词设计](prompt-contract/README.md)
- [结构化输出与自动修复](structured-repair/README.md)
- [大模型网关（LLM Gateway）](gateway-fallback/README.md)
- [LLM 统一模型调用服务](model-service/README.md)
- [模型调用与网关复习清单](model-review/README.md)

## 工具调用与 MCP

- [概述](tools-overview/README.md)
- [Function Calling 与 Tool Use](tool-call-gate/README.md)
- [Tool Runtime](tool-snapshot/README.md)
- [MCP 协议](mcp-session/README.md)
- [工具治理与权限](refund-approval/README.md)
- [工具基础设施](cancellation/README.md)
- [Harness 插件的注册与卸载](plugin-lifecycle/README.md)
- [工具调用与 MCP 复习清单](tools-review/README.md)

## Agent 循环与编排

- [概述](orchestration-overview/README.md)
- [从 Tool Agent 到 Agent Loop](loop-stop/README.md)
- [ReAct 与 Plan-and-Execute](react-plan/README.md)
- [循环终止与死循环识别](loop-termination/README.md)
- [任务中断与恢复](loop-recovery/README.md)
- [用 pi 实现 Codebase Agent](pi-codebase-agent/README.md)
- [从业务 SOP 到 TDD 验收](sop-testing/README.md)
- [AI 与工程师的分工](ai-responsibilities/README.md)
- [Planning 与任务拆解](planning/README.md)
- [状态机与 Checkpoint](resume-write/README.md)
- [Sandbox 执行边界](workspace/README.md)
- [Agent Harness 如何验证一次代码修改](acceptance-gate/README.md)
- [LangGraph 与 Agent 编排](interrupt-resume/README.md)
- [Codebase Agent 如何交付一次仓库任务](code-eval/README.md)
- [Agent 循环与编排复习清单](orchestration-review/README.md)

## 上下文、记忆与检索

- [Context Engineering · 上下文工程](context-pack/README.md)
- [Working Memory 与任务上下文](working-memory/README.md)
- [长期记忆与跨会话复用](memory-scope/README.md)
- [RAG 检索与重排](retrieval-rank/README.md)
- [LLM Wiki 与知识资产治理](wiki-impact/README.md)
- [给 Codebase Agent 接入记忆与检索](hybrid-search/README.md)
- [上下文、记忆与检索复习清单](memory-review/README.md)

## 多智能体与评测

- [Multi-Agent 与 Subagent](delegation/README.md)
- [子任务委托与结果验收](review-merge/README.md)
- [Skill 系统与按需加载](skill-trace/README.md)
- [Agent Eval 与 Trace](trial-metrics/README.md)
- [Eval Lab 评测工作台](paired-eval/README.md)
- [多智能体与评测复习清单](evaluation-review/README.md)

## 部署与可观测性

- [模型服务与推理部署](inference-latency/README.md)
- [性能与成本优化](cache-layers/README.md)
- [Agent 可观测性与回放](policy-replay/README.md)
- [Agent 监控与告警](monitoring/README.md)
- [版本管理、灰度与回滚](canary-release/README.md)
- [生产级 Agent 平台](platform-replay/README.md)
- [部署与可观测性复习清单](operations-review/README.md)

## 工程专题

- [DeerFlow 的研究流程与断线恢复](replay-window/README.md)
- [电商 Agent 的加购与结算确认](cart-confirm/README.md)
- [单步输出上限与累计用量](output-budget/README.md)
