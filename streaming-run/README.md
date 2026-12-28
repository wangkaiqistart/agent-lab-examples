# 断线重连，模型会再跑一次吗？

用一次生成和三个订阅读出 20、2、20 条事件。把断线、上游异常和取消放在不同位置，区分执行端与订阅端。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/streaming-run/)

相关笔记　[Streaming 流式输出](https://agent.wwkq.top/kb/lesson/streaming-run/)

## 复现

需要了解 HTTP 长连接与 SSE 的事件编号。重连前记下最后收到的编号。

进入本目录，使用 Python 3.12 的独立环境。先安装当前示例的依赖。

```sh
python -m pip install -r requirements.txt
python app.py
python -m unittest discover -v
```

## 从代码里找证据

### 任务启动才计一次生成

[`app.py · execute_run`](app.py)　先写进度事件，再消费上游。见到结束原因后继续读取用量。错误终态保留已经送出的部分文字。

### 编号后追加

[`app.py · append`](app.py)　序号从零开始，在写入时确定。每个任务只有一个终态，不能在关闭后追加文本。

### 重连从下一条开始

[`app.py · subscribe`](app.py)　游标表示已经处理完的最后一条。读取副本，既不改变日志，也不调用模型。

### 把增量编码为一帧

[`frames.py · encode_sse`](frames.py)　消息先做 JSON 编码，换行属于字符串内容。最后的空行才标识这条 SSE 事件已经结束。

### 用本地客户端重连

[`live.py · build`](live.py)　运行 python live.py。先创建任务，再订阅同一个编号。首轮收到开始、两段文字和完成事件，用游标 1 重连只补后两条。

### 失败时不能从头拼接

[`test_stream.py · test_partial`](test_stream.py)　第一个片段已经送出后注入超时。保留半句并检查模型调用次数，禁止重试产生两段互相冲突的回答。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 21 项，关键用例见 [`test_stream.py`](test_stream.py)。

```text
各次订阅 20 2 20
上游调用 1 用量 {'total_tokens': 12}
增量拼接 除数为零时会抛出异常。
```

## 关键测试

**已经发出“除数”后断流，页面应该保留什么？**

让上游在首段之后超时。最后事件是 run.failed，partial_text 仍为“除数”，发送次数为 1。这样可以同时发现丢失正文和重复执行。

[查看断言 · `StreamTests.test_partial`](test_stream.py#L39)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_stream.StreamTests.test_partial
```

## 换一个条件

把游标从 17 改成 18。比较拼接发出的增量和终态中的全文，再删掉用量片段，观察哪个字段变为未知。

## 验证边界

app.py 用内存回放，含 16 条进度。收到任意上游分片后就不重试。live.py 用 FastAPI 测试客户端，省去进度和重试，正常时共四条事件。两个实验均使用合成分片，订阅断开不会取消任务，进程退出后历史清空。

## 同一目录里的扩展练习

- [`python consumer.py`](consumer.py)　把带换行的中文按字节拆开，再从 SSE 数据帧还原文字。
