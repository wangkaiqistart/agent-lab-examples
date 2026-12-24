# 同一份回答，流式和普通接口能对得上吗？

用确定性回声替身演示请求校验、草稿管理、SSE 结束帧和中途失败。对比 HTTP 状态与业务终态。

## 复现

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

下面是标准输出。另用 [`test_app.py`](test_app.py) 核对 19 项测试，诊断日志和测试耗时无需逐字匹配。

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

[本机启动、HTTP 检查与容器实验](SERVICE.md)
