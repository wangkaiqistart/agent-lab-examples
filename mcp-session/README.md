# 调用没成功，订单服务收到请求了吗？

用本机两个进程交换逐行 JSON 消息。跟踪模型调用 ID、协议请求 ID 与业务状态，判断失败发生在谁手里。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/mcp-session/)

相关笔记　[MCP 协议](https://agent.wwkq.top/kb/lesson/mcp-session/) · [读懂 MCP 配置与调用过程](https://agent.wwkq.top/kb/primer/mcp-config/) · [MCP、A2A 与 AG-UI 的分工](https://agent.wwkq.top/kb/primer/protocols/)

## 复现

会读 JSON 请求与响应即可。从请求编号找到对应的成功结果或错误。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python host.py
python -m unittest discover -v
```

## 从代码里找证据

### 只接入已知动作

[`host.py · discover_tools`](host.py)　宿主先完成握手，核对服务声明，再用限定名指向允许的动作。同名映射冲突会被拒绝。

### 识别协议故障

[`host.py · request`](host.py)　JSON-RPC 错误、版本或编号不匹配会抛出 ValueError，断线会抛出 ConnectionError。上层调用者负责处理，不把这些异常写成查无订单。

### 在发送前检查参数

[`host.py · invoke`](host.py)　缺参和错误别名留在本地。收到服务端的业务错误后，才回填带原调用编号的 MCP_TOOL_ERROR。

### 只处理白名单方法

[`server.py · dispatch`](server.py)　服务端独立校验参数，订单不存在属于业务失败。日志不得混入标准输出协议帧。

### 检查三条路径

[`test_exchange.py · test_paths`](test_exchange.py)　测试真正启动一个 Python 子进程，逐条比较发送次数与模型下一轮可以读到的内容。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 10 项，关键用例见 [`test_exchange.py`](test_exchange.py)。

```text
c0 pending 服务调用 1
c1 INVALID_ARGUMENT 服务调用 0
c2 MCP_TOOL_ERROR 服务调用 1
```

## 关键测试

**缺少订单号和订单不存在，都需要发往服务端吗？**

比较每次调用前后的计数。有效查询返回 pending，缺参在本地拒绝且计数不变，未知订单返回 MCP_TOOL_ERROR 并多出一次请求。

[查看断言 · `Exchange.test_paths`](test_exchange.py#L28)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_exchange.Exchange.test_paths
```

## 换一个条件

省略订单号，再传入不存在的订单号。比较两次协议调用数和回填 ID，解释为什么不能统一记作网络错误。

## 验证边界

本机子进程固定使用 2025-11-25 和 orders_get_order，ord_1001 的状态是 pending。配套练习的 MCP 2.0.0 SDK 工程使用 orders__get_order，样本状态是 shipped，协议版本以客户端协商输出为准。这里每次只等待一个响应，未验证远程服务。

## 同一目录里的扩展练习

- [`python inspection.py`](inspection.py)　设备查询、界面结束、任务完成分开到达。核对哪一条消息能证明任务通过。

本目录是标准库实现的 stdio 子集。需要 SDK 握手与模型消息回填时，请看仓库内的 `lessons/mcp-session/example/`。该工程的服务名和订单状态单独定义。
