# 调用已超时，工具为什么还在运行？

让一个协程忽略取消，再对照读工具和写工具。把前台返回、后台结算和重试次数分开检查。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/cancellation/)

相关笔记　[工具基础设施](https://agent.wwkq.top/kb/lesson/cancellation/)

## 复现

需要了解协程、任务和异常传播。超时返回后，单独观察后台任务有没有退出。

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

演示的标准输出如下。上面的测试命令在本目录共收集 9 项，关键用例见 [`test_deadline.py`](test_deadline.py)。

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

把 retries 改为 2，先预测幂等读、非幂等读和幂等写分别会尝试几次，再对照 test_two_retries_depend_on_both_risk_and_idempotence。这里即使标了幂等，写入超时也要先查回执。

## 验证边界

真实 asyncio 任务与本地事件。测试用事件控制先后，不依赖机器延迟。没有发起远端写入，不能证明远端已取消。

## 同一目录里的扩展练习

- [`python tool_service.py`](tool_service.py)　重放一次已批准的取消申请，检查写入次数仍是 1。
