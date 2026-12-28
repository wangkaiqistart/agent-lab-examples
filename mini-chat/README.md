# 同一份回答，流式和普通接口能对得上吗？

用确定性回声替身演示请求校验、草稿管理、SSE 结束帧和中途失败。对比 HTTP 状态与业务终态。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/mini-chat/)

相关笔记　[用 FastAPI 搭建 CRUD 服务](https://agent.wwkq.top/kb/primer/fastapi/) · [Python 工程工具链](https://agent.wwkq.top/kb/primer/dependencies/) · [从 HTTP 报文读懂一次请求](https://agent.wwkq.top/kb/primer/http-request/) · [凭据、资源权限与浏览器跨域](https://agent.wwkq.top/kb/primer/cors/) · [SSE 分帧与流式响应](https://agent.wwkq.top/kb/primer/sse/) · [镜像、容器与 Dockerfile](https://agent.wwkq.top/kb/primer/dockerfile/) · [用 Compose 编排服务与依赖](https://agent.wwkq.top/kb/primer/compose/) · [用日志、配置和探针定位故障](https://agent.wwkq.top/kb/primer/diagnostics/) · [搭建可测试的流式聊天 API](https://agent.wwkq.top/kb/primer/streaming-chat/)

## 复现

需要了解 HTTP 的请求体与响应体。先记下普通请求的完整答案，用它核对流式拼接结果。

进入本目录，使用 Python 3.12 的独立环境。先安装当前示例的依赖。

```sh
python -m pip install -r requirements-dev.txt
python replay.py
python -m pytest -q
```

## 从代码里找证据

### 入口先检查消息

[`app.py · Chat`](app.py)　模型名和角色先过字段校验，最后一条必须来自用户。错误输入在发送响应头之前返回。

### 用同一份文字做对照

[`app.py · chunks`](app.py)　普通接口和流式接口都消费这份异步数据，消除两次真实生成带来的随机差异。

### 确认成功和失败各自的终点

[`app.py · events`](app.py)　已输出首段之后发生超时，保留已有内容并发送错误帧。取消则继续向上抛出，避免伪造正常结束。

### 核对反例

[`test_app.py · test_failure_after_output_does_not_restart`](test_app.py)　测试替身故意中途失败。检查已送达内容没有重复，随后也没有正常完成帧。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 22 项，关键用例见 [`test_app.py`](test_app.py)。

```text
回声：周五发版吗 分段 2 普通响应与流式拼接一致
```

## 关键测试

**首段已经发出后超时，服务会重新生成一份回复吗？**

把生成器替换为首段后超时的版本。解码后只能看到一个序号为 1 的 delta 和一个 sent 为 1 的 failed，不能再出现第二次开头或正常结束。

[查看断言 · `test_failure_after_output_does_not_restart`](test_app.py#L106)。在当前目录单独运行这项测试。

```sh
python -m pytest -q test_app.py::test_failure_after_output_does_not_restart
```

## 换一个条件

让替身先产出一段文字再超时，观察 HTTP 状态、错误帧和 done 事件能否同时成立。

## 验证边界

使用 FastAPI 测试客户端和本地回环地址。进程内的草稿随服务退出而丢失，没有账号隔离或真实模型调用。

## 同一目录里的扩展练习

- [`python access.py`](access.py)　依次检查预检、无身份、无权限和本人读取，四次请求只查一次数据。

[本机启动、HTTP 检查与容器实验](SERVICE.md)
