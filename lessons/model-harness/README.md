# 模型调用与 Harness 基础

模型调用与网关 · [阅读笔记](https://agent.wwkq.top/kb/lesson/model-harness/) · [对应源码研究](https://agent.wwkq.top/research/model-harness/)

先读 [实现提示词](prompt.txt)，再对照 [adapter.py](adapter.py)。

在本目录用 Python 3.12+ 运行 `python3 adapter.py`。

预期最后一行输出

    两种回执一致，截断已拒绝

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

[配套工程的启动方式与测试说明](example/README.md)

## 配套工程

进入 `example/`，安装 `requirements.txt` 中的依赖。运行 `python3 ticket_route.py` 查看工单分流，运行 `python3 patch_plan.py` 查看修改计划。`python3 -m unittest -v` 的 20 项测试均通过。所有回执均为本地样本，未连接模型服务、值班系统或实际仓库。

- `example/patch_plan.py`
- `example/model_call.py`
- `example/ticket_route.py`
- `example/README.md`
- `example/requirements.txt`
- `example/docs/assets/ticket-policy.svg`
- `example/protocols.py`
- `example/test_routes.py`
