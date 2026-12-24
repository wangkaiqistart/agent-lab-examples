# 调用已超时，工具为什么还在运行？

让一个协程忽略取消，再对照读工具和写工具。把前台返回、后台结算和重试次数分开检查。

## 复现

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python deadline.py
python -m unittest discover -v
```

## 从代码里找证据

### 把返回与结束分开

[`deadline.py · attempt`](deadline.py)　到期后发出取消信号，调用方先获得超时结果。仍在运行的任务被登记，稍后可观察其终态。

### 写操作只进入一次

[`deadline.py · invoke`](deadline.py)　即使配置误标幂等，写入超时仍要先核对业务回执。只读且幂等才消耗额外次数。

### 回收迟到的结果

[`deadline.py · drain`](deadline.py)　取消可能被忽略。对保留的任务显式收尾，不能把超时视作已经清理。

### 用事件固定先后

[`test_deadline.py · test_late_result`](test_deadline.py)　收到超时后才允许后台提交模拟回执，验证最先返回的结果无法说明实际副作用。

## 如何核对结果

下面是标准输出。另用 [`test_deadline.py`](test_deadline.py) 核对 3 项测试，诊断日志和测试耗时无需逐字匹配。

```text
write TOOL_TIMEOUT 实际尝试 1
read TOOL_TIMEOUT 实际尝试 4
```

## 关键测试

**调用方收到超时后，处理器还可能写入吗？**

用事件暂停接到取消信号的处理器。超时时回执列表为空，放行后能读到“已受理”。回收任务后待处理集合必须清空。

[查看断言 · `DeadlineTests.test_late_result`](test_deadline.py#L28)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_deadline.DeadlineTests.test_late_result
```

## 换一个条件

保留幂等声明，只把风险从 read 改成 write。观察在同样的重试预算下，处理次数如何变化。

## 验证边界

真实 asyncio 任务与本地事件。测试用事件控制先后，不依赖机器延迟。没有发起远端写入，不能证明远端已取消。
