# 调用没成功，订单服务收到请求了吗？

用本机两个进程交换逐行 JSON 消息。跟踪模型调用 ID、协议请求 ID 与业务状态，判断失败发生在谁手里。

## 复现

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python host.py
python -m unittest discover -v
```

## 从代码里找证据

### 只接入已知动作

[`host.py · discover_tools`](host.py)　宿主先完成握手，核对服务声明，再用限定名指向允许的动作。同名映射冲突会被拒绝。

### 在发送前检查参数

[`host.py · invoke`](host.py)　本地拒绝不产生远程尝试，业务失败必须已经收到服务返回。消息 ID 由宿主写入。

### 只处理白名单方法

[`server.py · dispatch`](server.py)　服务端独立校验参数，订单不存在属于业务失败。日志不得混入标准输出协议帧。

### 检查三条路径

[`test_exchange.py · test_paths`](test_exchange.py)　测试真正启动一个 Python 子进程，逐条比较发送次数与模型下一轮可以读到的内容。

## 如何核对结果

下面是标准输出。另用 [`test_exchange.py`](test_exchange.py) 核对 3 项测试，诊断日志和测试耗时无需逐字匹配。

```text
c0 pending 服务调用 1
c1 INVALID_ARGUMENT 服务调用 0
c2 MCP_TOOL_ERROR 服务调用 1
```

## 关键测试

**缺少订单号和订单不存在，都需要发往服务端吗？**

比较每次调用前后的计数。有效查询返回 pending，缺参在本地拒绝且计数不变，未知订单返回 MCP_TOOL_ERROR 并多出一次请求。

[查看断言 · `Exchange.test_paths`](test_exchange.py#L24)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_exchange.Exchange.test_paths
```

## 换一个条件

省略订单号，再传入不存在的订单号。比较两次协议调用数和回填 ID，解释为什么不能统一记作网络错误。

## 验证边界

只实现本地 stdio 的初始化、工具发现和调用子集。固定订单、单次在途请求，不宣称兼容完整 SDK 或验证远程服务。
