# 工具执行成功，就能在任务便签上打勾吗？

把模型建议、工具调用和断言结果写入 JSONL，重新打开后按版本和调用编号恢复事实，处理无回执的写入。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/working-memory/)

相关笔记　[Working Memory 与任务上下文](https://agent.wwkq.top/kb/lesson/working-memory/) · [会话、用户和项目记忆](https://agent.wwkq.top/kb/primer/memory-scopes/)

## 复现

会读 JSON 文件即可。先区分建议、执行记录和验证结论。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python memory.py
python -m unittest discover -v
```

## 从代码里找证据

### 只追加发生过的事件

[`memory.py · record`](memory.py)　意图、回执和测试结果分别写入。落盘的事件可供另一次读取恢复状态。

### 区分承诺、执行与验收

[`memory.py · restore`](memory.py)　建议只会改变便签。结果必须匹配当前版本的请求。写入后清空旧结论，先等待复测。

### 重放临界点

[`memory.py · fixture`](memory.py)　用恰好到期的时刻计算返回值，工具执行完毕，业务断言却失败。

### 模拟回执丢失

[`test_memory.py · test_unknown_write`](test_memory.py)　保留未确认状态，等待查询。追加回执后恢复新版本，旧版失败不能变成新版验证结果。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 9 项，关键用例见 [`test_memory.py`](test_memory.py)。

```text
{"source": "test-001", "version": "v1", "tool_ok": true, "expected": false, "actual": true, "assertion_passed": false}
待核对 ('write', 'patch')
```

## 关键测试

**测试工具执行成功，也记录了修复建议，重启后能标记为修好吗？**

恢复日志后工具状态为成功，业务断言仍失败，版本仍是 v1。没有已确认的写入回执，修复建议不能改变当前事实。

[查看断言 · `Memory.test_proposal_is_not_a_receipt`](test_memory.py#L22)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_memory.Memory.test_proposal_is_not_a_receipt
```

## 换一个条件

复制两份待确认的日志，分别追加 confirmed 为数字 1 和布尔值 true 的回执。第一份应被拒绝。再读第二份，查看 v2 是否清空了旧事实，补入 test-002 的结果后再判断测试是否通过。

## 验证边界

操作和便签来自合成事件，实际写入临时文件并计算布尔表达式。没有改动项目文件，也不实现多写者并发。
