# 上游超时后，哪一个字开始不能换模型？

同一笔差旅咨询先生成检索词，再逐段发送回答。一次在收到首段前失败，另一次在首段发出后失败。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/gateway-fallback/)

相关笔记　[大模型网关（LLM Gateway）](https://agent.wwkq.top/kb/lesson/gateway-fallback/)

## 复现

先了解 HTTP 请求与 SSE 增量。对照两次超时各发生在第一段文字之前还是之后。

进入本目录，使用 Python 3.12 的独立环境。先安装当前示例的依赖。

```sh
python -m pip install -r requirements.txt
python gateway.py
python -m unittest discover -v
```

## 从代码里找证据

### 模板验证在请求前

[`gateway.py · build_messages`](gateway.py)　只识别一个模板和一个产品名。调用方提供的变量经过限制才进入系统消息。

### 区分重试和切换

[`gateway.py · call_with_fallback`](gateway.py)　只接受指定的检索词结构。Python 中 True 和 1 相等，这里用排序后的 JSON 区分两者。只有超时和连接失败才消耗重试机会。

### 划出首段输出边界

[`gateway.py · stream_with_fallback`](gateway.py)　首段之前可换模型，非空增量发出后只能显式报告失败。空字符串不能抢占这条边界。

### 对照两处状态

[`test_gateway.py · test_partial`](test_gateway.py)　HTTP 200 表示响应已开始。测试还读取失败帧、核对实际尝试模型，并检查同一请求的记录。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 12 项，关键用例见 [`test_gateway.py`](test_gateway.py)。

```text
{"query":"差旅交通费报销条件"}
general-primary → general-primary → general-backup success
general-primary → general-backup success
general-primary failed
```

## 关键测试

**状态码是 200，为什么仍要检查最后一个事件？**

主路由输出半句后超时。响应中出现 response.failed，备用文本没有出现。用响应头里的请求编号核对轨迹，其中只有主路由的一次尝试。

[查看断言 · `TestGateway.test_partial`](test_gateway.py#L97)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_gateway.TestGateway.test_partial
```

## 换一个条件

让主模型传出一个空字符串后超时，再换成非空文字。对照备用模型调用次数、末帧和对应的 Trace。

## 验证边界

FastAPI 测试客户端访问三个内存接口。模型输出与等待由替身提供。结构化结果仅支持检索词，普通请求记录返回的样本用量，流式用量未知。没有计算价格或接入业务系统。
