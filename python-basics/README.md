# 一批聊天消息，怎样从输入检查走到并发查询？

倒序找有效提问，检查新请求是否以用户消息结尾，再用可控事件核对超时重试和并发等待。每个片段也可以单独运行。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/python-basics/)

相关笔记　[Python 语言快速上手](https://agent.wwkq.top/kb/primer/chat-messages/) · [异常传播、清理与重试](https://agent.wwkq.top/kb/primer/exception-retry/) · [用 asyncio 并发等待外部服务](https://agent.wwkq.top/kb/primer/asyncio/) · [Pydantic 数据建模](https://agent.wwkq.top/kb/primer/pydantic/)

## 复现

从列表、字典和函数开始。第一次接触异步代码时，可以先跑消息检查，再看并发部分。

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

演示的标准输出如下。上面的测试命令在本目录共收集 12 项，关键用例见 [`test_basics.py`](test_basics.py)。

```text
有效提问 周五发版吗
查询结果 已就绪
并发读取 ('订单完成', '政策完成')
```

## 关键测试

**连续超时后，异常链保留了哪一次超时？**

让两次查询分别抛出不同的 TimeoutError。检查恰好调用 2 次，且 LookupUnavailable 的 __cause__ 就是第二次的异常对象。

[查看断言 · `Basics.test_keep_cause`](test_basics.py#L33)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_basics.Basics.test_keep_cause
```

## 换一个条件

把最后一条用户消息改成纯空白。比较宽松历史查找与严格新请求的结果，再用不可恢复的输入错误替换第一次超时。

## 验证边界

允许用户连发两条消息，末条必须是有效提问。读取历史时可跳过空白和非文本，新请求则拒绝这些内容。并发实验用本地替身。

## 同一目录里的扩展练习

- [`python transcript.py`](transcript.py)　逐行读取两人的会话，分别核对最后一问和有效问题数。
- [`python async_requests.py`](async_requests.py)　并发查询订单、政策和库存，结果仍按输入顺序返回。
