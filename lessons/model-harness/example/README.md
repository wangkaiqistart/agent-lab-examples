# 从登录工单到修改计划

这份工程使用 Python 3.12 和 Pydantic 2。代码用预设回复演练请求、纠错和业务判断，不发起网络请求，不派单，不改动业务文件。

![登录工单经历超时、空理由和高优先级候选，三次请求共享预算。宿主未独立确认时转为待核实，已确认时仅保留建议。](docs/assets/ticket-policy.svg)

## 运行

在解压后的 `example/` 目录操作。先激活独立的虚拟环境，安装依赖时可能需要访问软件源。

```sh
python3 -m pip install -r requirements.txt
python3 ticket_route.py
python3 patch_plan.py
python3 -m unittest -v
```

- `ticket_route.py` 让两种适配器分别经历超时、空理由和补写。观察 3 次请求，结果为待核实。普通工单直接返回账号组建议。
- `patch_plan.py` 使用同一套策略。每个适配器第一次都没写文件路径，第二次返回 `tests/test_login.py`。这里只给计划，程序不会执行编辑。
- `test_routes.py` 有 20 项测试，覆盖拒答、截断、限流、累计时限和纠错上限。把外层标成已完成，末条消息保留 `in_progress`，应当只发一次请求并报告 `incomplete`。还检查了非法等待时间、空工单和修改计划遇到限流或拒答时的请求次数。所有测试通过时最后输出 `OK`。

## 改一个输入，看看结果

1. 在 `ticket_route.py` 的主程序里，给 `run = route_ticket(...)` 加上 `incident_confirmed=True`。保留原断言再跑，待核实的断言应失败。把这一条断言改成检查 `run.error is None`、`run.value.priority == "high"` 和 `len(run.history) == 3` 后，再运行一次。
2. 把一条建议的 `reason` 改成五个空格。只检查长度会放行，去掉空白再检查会拒绝。把 `TicketRoute` 中的 `str_strip_whitespace` 暂时改为 `False`，运行 `python3 -m unittest test_routes.CallTests.test_blank_and_unknown_fields_are_not_accepted`，确认测试发现了变化。做完后恢复。
3. 把 `patch_plan.py` 主程序里 `fixed` 的路径改为 `"other.py"`。将后面的断言和打印语句换成 `print(run.error, len(run.history))`。应看到 `file_path: value_error 2`，两次请求后就停止。

`protocols.py` 组装请求、归一回执。`model_call.py` 管理每次请求的预算和整个任务的状态。`ModelResult.usage` 是合成回执中的总用量，缺失时保持未知。`request_id` 来自离线样本提供的请求元数据，`trace_id` 由程序为每次任务生成。

示例用字符数估算输入量，真实接口需使用目标模型对应的计数规则。这里的替身记录剩余秒数，真实客户端要把它应用到网络超时设置。试验使用内存中的文件清单，没有连接真实仓库。

两个分步实现提示词在上一级的 `steps.txt`。上一级的 `adapter.py` 只需标准库，适合先练习读取回执。
