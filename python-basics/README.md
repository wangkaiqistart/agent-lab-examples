# 一批聊天消息，怎样从输入检查走到并发查询？

倒序找有效提问，拒绝错误的角色顺序，再用可控事件核对超时重试和并发等待。每个片段也可以单独运行。

## 复现

进入本目录，使用 Python 3.12 的独立环境。先安装当前示例的依赖。

```sh
python -m pip install -r requirements.txt
python basics.py
python -m unittest discover -v
```

## 从代码里找证据

### 从历史中找可读问题

[`last_question.py · last_question`](last_question.py)　只读原列表，跳过空白和其他角色。历史容错与新请求的校验是两种职责。

### 先看字段，再看顺序

[`request_model.py · check_turn`](request_model.py)　消息列表先保证非空。通过字段检查后，模型级校验还要求末条必须是新问题。

### 把异常原因留给上层

[`retry.py · lookup`](retry.py)　只重试可恢复的查询超时。连续失败时抛出业务异常，保留原始原因。

### 证明等待真的重叠

[`parallel.py · demo`](parallel.py)　两个协程都进入读取才会释放事件。如果把创建任务改成依次等待，将触发外层超时。

## 如何核对结果

下面是标准输出。另用 [`test_basics.py`](test_basics.py) 核对 5 项测试，诊断日志和测试耗时无需逐字匹配。

```text
有效提问 周五发版吗
查询结果 已就绪
并发读取 ('订单完成', '政策完成')
```

## 关键测试

**连续两次超时，调用方还能定位最初的失败原因吗？**

让读取函数每次都抛出 TimeoutError。检查调用次数恰好为 2，最终异常为 LookupUnavailable，且原始超时仍可从异常链找到。

[查看断言 · `Basics.test_keep_cause`](test_basics.py#L32)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_basics.Basics.test_keep_cause
```

## 换一个条件

把最后一条用户消息改成纯空白。比较宽松历史查找与严格新请求的结果，再用不可恢复的输入错误替换第一次超时。

## 验证边界

验证嵌套消息、异常链与协程调度。工具读取为本地替身，没有发起网络调用或测量外部服务延迟。
