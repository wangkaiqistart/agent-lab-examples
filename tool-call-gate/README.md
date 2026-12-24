# Tool Call 到 handler 之间，程序检查了什么？

固定一次订单查询，逐项撤销过滤条件、读取权限和审批。观察 handler 调用次数、原始调用 ID 和反馈给模型的错误。

## 复现

进入本目录，使用 Python 3.12 的独立环境。先安装当前示例的依赖。

```sh
python -m pip install -r requirements.txt
python tool_runtime.py
python -m unittest discover -v
```

## 从代码里找证据

### 暴露协议，保留策略

[`tool_runtime.py · to_model_tool`](tool_runtime.py)　提供给模型的工具只有名称、说明和输入约定，身份、风险与处理器都留在 Runtime。

### 把跨字段校验留在程序内

[`order_schemas.py · require_filter`](order_schemas.py)　必须给出状态或创建日期。模型即使通过 JSON 的语法检查，空参数仍会在本地被拒绝。

### 依次检查输入、授权和结果

[`tool_runtime.py · execute`](tool_runtime.py)　业务函数只在全部前置条件满足后执行。只读且幂等的瞬时故障可以消耗重试预算。输出错误不进入修复循环。

### 让每个结果带着调用编号

[`tool_batch.py · execute_bound`](tool_batch.py)　并行任务完成顺序可以改变。用原始 ID 收集，不靠列表下标猜配对关系。

### 检查下一轮实际输入

[`minimal_tool_loop.py · roundtrip`](minimal_tool_loop.py)　结果写入历史时先保留 assistant 请求，再追加对应的 tool 消息。验证模型输入不泄露内部状态。

### 识别已经发生的调用

[`test_gate.py · test_bad_output`](test_gate.py)　处理器额外返回用户标识，输出模型拒绝这个结果。调用次数是一次，不能误记为未执行。

## 如何核对结果

下面是标准输出。另用 [`test_gate.py`](test_gate.py) 核对 14 项测试，诊断日志和测试耗时无需逐字匹配。

```text
call_0 INVALID_ARGUMENT 处理次数 0
call_1 INVALID_ARGUMENT 处理次数 0
call_2 OK 处理次数 1
{"orders":[{"order_id":"A","status":"pending","created_at":"2026-08-01","amount_cents":1200}]}
```

## 关键测试

**返回值多带了用户标识，应该算调用前拒绝吗？**

让处理器在空订单列表之外返回 user_id。检查处理器确实执行过一次，末条轨迹记录 INVALID_OUTPUT。输出被拒收时，调用本身已经发生。

[查看断言 · `GateTests.test_bad_output`](test_gate.py#L88)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_gate.GateTests.test_bad_output
```

## 换一个条件

把 limit 改成字符串，再将处理器改成多返回一个 user_id。比较两个错误码，观察哪一个发生在真实调用之后。

## 验证边界

Pydantic 校验和异步超时真实执行，订单来自固定内存样本。示例审批仅用于一次会话的只读演示，真实退款另需绑定主体与完整参数。
