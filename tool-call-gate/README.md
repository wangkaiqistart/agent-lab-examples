# Tool Call 到 handler 之间，程序检查了什么？

只查昨天的未支付订单，日期和身份由谁限定？两笔同名查询逆序返回，如何把超时和已付款分别对回原订单？再用八种情境核对执行次数与失败恢复。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/tool-call-gate/)

相关笔记　[Function Calling 与 Tool Use](https://agent.wwkq.top/kb/lesson/tool-call-gate/) · [工具的用途、接入方式与风险](https://agent.wwkq.top/kb/primer/tool-risks/) · [概述](https://agent.wwkq.top/kb/lesson/tools-overview/) · [工具调用与 MCP 复习清单](https://agent.wwkq.top/kb/lesson/tools-review/)

## 复现

先认清工具名、调用编号和参数。检查执行次数时只数真正进入处理函数的调用。

进入本目录，使用 Python 3.12 的独立环境。先安装当前示例的依赖。

```sh
python -m pip install -r requirements.txt
python scenarios.py
python -m unittest discover -v
```

## 从代码里找证据

### 先固定问题，再改变一个条件

[`scenarios.py · replay`](scenarios.py)　场景脚本只预设提议、回答和故障。每条观察都从循环实际写回的 tool 消息提取，处理器入口另行计数。

### 基础版可以按状态查

[`order_schemas.py · SearchOrdersInput`](order_schemas.py)　status 与 created_from 至少给一项，limit 默认 10，最多 50。pending 表示待处理。此版没有结束日期，返回 orders。

### 按日版限定两个端点

[`day_orders.py · DateRangeInput`](day_orders.py)　created_from、created_to 和支付状态都必填。unpaid 表示未付款，limit 默认 20，最多 100。运行 python day_orders.py，同时核对 total 与 orders。

### 对照查单前后的两轮模型输入

[`model_select.py · run_order_agent`](model_select.py)　运行 python model_select.py。首轮只有业务日期、用户问题和公开工具选项。第二轮多了查单提议和对应的工具结果。改用无读取权限的身份，只有一轮请求，无法确认订单数量。

### 只查询昨天创建的未支付订单

[`day_orders.py · yesterday_call`](day_orders.py)　运行 python day_orders.py。以 12 月 3 日为业务日，查询起止日期都填 12 月 2 日。日期区间版和只有起始日的基础版分别装配，不能把待处理当作未支付。

### 按当前用户过滤后再计数

[`day_orders.py · filter_orders`](day_orders.py)　只保留当前用户名下、支付状态和日期都相符的合成订单。total 是符合条件的总数，limit 只限制这次返回的条数。

### 对照两条同名调用

[`lookup_pair.py · lookup_pair`](lookup_pair.py)　运行 python lookup_pair.py，逐条比对 order_pair.json。call_B 先返回 ord_456 已付款，call_A 后返回超时。下一轮按原始 ID 取回结果。

### 暴露协议，保留策略

[`tool_runtime.py · to_model_tool`](tool_runtime.py)　提供给模型的工具只有名称、说明和输入约定，身份、风险与处理器都留在 Runtime。

### 区分可见工具与执行许可

[`conversation.py · model_request`](conversation.py)　可见时加入工具定义和自动选择选项。没有工具仍能回答，若旧消息仍提出调用，程序还要在执行前核对权限。

### 保留提议，检查整批编号

[`conversation.py · chat`](conversation.py)　先核对消息格式和调用 ID，再按顺序处理。确认相互独立的查询才能开启并行。收齐对应结果后才请求下一轮。

### 把跨字段校验留在程序内

[`order_schemas.py · require_filter`](order_schemas.py)　必须给出状态或创建日期。模型即使通过 JSON 的语法检查，空参数仍会在本地被拒绝。

### 依次检查输入、授权和结果

[`tool_runtime.py · execute`](tool_runtime.py)　业务函数只在全部前置条件满足后执行。只读且幂等的瞬时故障可以消耗重试预算。输出错误不进入修复循环。

### 核对获批的具体内容

[`tool_runtime.py · approval_key`](tool_runtime.py)　这里把用户、调用编号、工具名和原始参数文本一起比较。多一个空格也会失配。真实写操作还要核对有效期、票据消费状态和业务回执。

### 让每个结果带着调用编号

[`tool_batch.py · execute_bound`](tool_batch.py)　并行任务完成顺序可以改变。用原始 ID 收集，不靠列表下标猜配对关系。

### 检查下一轮实际输入

[`minimal_tool_loop.py · roundtrip`](minimal_tool_loop.py)　结果写入历史时先保留 assistant 请求，再追加对应的 tool 消息。验证模型输入不泄露内部状态。

### 把超时留给正确的查询

[`test_gate.py · test_reverse_completion_keeps_partial_success`](test_gate.py)　call_B 先查到已付款订单 C，call_A 超时。检查结果归属以及最终回答，防止把查询失败说成没有订单。

### 对照修正与重试

[`test_gate.py · test_repair_changes_call_retry_keeps_call`](test_gate.py)　补齐筛选条件需要新提议。瞬时故障由 Runtime 在同一编号内重试。两边查到的订单相同，轮数和执行次数不同。

### 识别已经发生的调用

[`test_gate.py · test_bad_output`](test_gate.py)　处理器额外返回用户标识，输出模型拒绝这个结果。调用次数是一次，不能误记为未执行。

### 核对最小工具协议

[`test_gate.py · test_search_orders_protocol_exercise`](test_gate.py)　检查模型能看见的字段，再用两个编号分别查未支付与已支付。核对每条回填的编号和订单状态，避免只验证响应数量。

### 核对下一轮请求里的提议和结果

[`test_gate.py · test_result_only_appears_in_second_request`](test_gate.py)　对比两轮请求里的消息角色和订单明细，检查调用编号与轨迹一致。再切换身份或业务日期，确认回答随实际查询结果变化。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 39 项，关键用例见 [`test_gate.py`](test_gate.py)。

```text
正常查询 call_A=OK 处理器 1 次
直接回答 无调用 处理器 0 次
无可见工具 无调用 处理器 0 次
越权提议 call_A=PERMISSION_DENIED 处理器 0 次
修正参数 call_A=INVALID_ARGUMENT call_B=OK 处理器 1 次
原参重试 call_A=OK 处理器 2 次
部分超时 call_B=OK call_A=TIMEOUT 处理器 2 次
输出异常 call_A=INVALID_OUTPUT 处理器 1 次
```

## 关键测试

**返回值多带了用户标识，应该算调用前拒绝吗？**

让处理器在空订单列表之外返回 user_id。检查处理器确实执行过一次，末条轨迹记录 INVALID_OUTPUT。输出被拒收时，调用本身已经发生。

[查看断言 · `GateTests.test_bad_output`](test_gate.py#L88)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_gate.GateTests.test_bad_output
```

## 换一个条件

先把查询上限改成字符串，再让处理器多返回一个 user_id。分别检查错误码、处理器次数和回填编号。用 python scenarios.py --json 可以对照 cases.json 的原始记录。

## 验证边界

模型提议和回答由脚本模拟。日期查询和按单号查询使用独立的合成数据。实际运行 Python 循环、校验、授权、处理器和回填。乱序用事件控制，部分超时由异常注入，另有独立协程超时测试。未调用在线模型、真实订单或支付服务。

## 同一目录里的扩展练习

- [`python tool_runtime.py`](tool_runtime.py)　两次错误参数后再给合法参数，查看处理器到底执行了几次。
- [`python conversation.py`](conversation.py)　检查回填给下一轮的订单内容。
- [`python day_orders.py`](day_orders.py)　锁定业务日期，核对昨天的未支付订单。
- [`python model_select.py`](model_select.py)　对照首轮和次轮的模型请求。
- [`python lookup_pair.py`](lookup_pair.py)　同一工具并发查询两笔订单，按调用编号区分成功与超时。
