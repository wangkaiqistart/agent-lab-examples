# 聊天服务的两种响应

[阅读笔记](https://agent.wwkq.top/kb/primer/streaming-chat/) · 解压后请从上一级目录的 `steps.txt` 查看分步实现提示词。

这个服务接收新的用户提问。默认模型别名 `demo` 映射到 `offline`，普通回答为“你好，离线示例！”。事件流依次发出启动信息、三段文字和 `[DONE]`。固定回复与提问内容无关，演示不需要访问凭据。

## 先跑离线测试

在解压后的 `example/` 目录使用 Python 3.12。下面用 macOS 或 Linux 的 shell，首次安装依赖要访问软件源。测试通过内存传输验证 SDK，不会向模型供应商发送问题。

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
CHAT_DEMO=true python -m pytest -q
CHAT_DEMO=true python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

打开[本机演示页](http://127.0.0.1:8000/demo)，切换“逐段显示”，用同一句话请求两次。内容应相同，请求编号应不同。按“停止”后再发一条。终端中用 Ctrl+C 退出。端口冲突时，一并改启动参数、浏览器和下面的地址。

```sh
base=http://127.0.0.1:8000
curl -i "$base/health/ready"
curl -sS "$base/models"
body='{"messages":[{"role":"user","content":"谁确认了发版时间？"}]}'
curl -i "$base/chat" -H 'Content-Type: application/json' -d "$body"
curl -iN "$base/chat/stream" -H 'Content-Type: application/json' -d "$body"
```

## 如何排查半句回答

1. 在 `app/models/schemas.py` 查输入。消息为空、正文全是空白、末条来自助手或参数越界，预期 422。未知模型别名返回 400。
2. 在 `app/services/llm_client.py` 查终态。只接受有效正文和正常停止的在线文本回答。`length` 表示截断，只有用量的帧不能代替 `stop`。
3. 在 `app/routers/chat.py` 查响应。普通路径失败为 502，流开始后可能已有 HTTP 200。读到 `error` 就保留前缀并标记失败，遇到连接中断不得补出 `[DONE]`。
4. 运行 `python -m pytest -q tests/test_sdk_stream.py`。这里用真实 OpenAI Python SDK 解码本地构造的回包，还会在等待第二段时取消，检查单次响应已释放。连接中断、取消和完整结束分开验证。

## 容器练习

先关掉占用 8000 的本机进程。在新解压的空白练习目录使用 Docker Compose 2.24.0 或更新版本。选独立项目名，当前 shell 内沿用。构建和启动可能下载镜像与依赖。

```sh
export COMPOSE_PROJECT_NAME=agentlab_chat_study
docker compose config --quiet
CHAT_DEMO=true docker compose up -d --build --wait
docker compose ps
docker compose logs --tail 20 api
curl -i http://127.0.0.1:8000/health/ready
docker compose down
```

容器默认使用生产格式日志，关闭文档，`/demo` 仍可在本机访问。`/health/ready` 只检查是否有适配器配置。可选的 `.env` 只能放本机实验配置，不要提交、分享或打印。不要让练习容器读取其他项目的配置文件。

切换到真实服务会发送消息，可能产生费用。请先确认授权和模型支持的参数。显式关闭 `CHAT_DEMO` 后，按 `.env.example` 提供对应的模型名、地址和凭据，再重启进程。两种别名都可用时默认选 `deepseek`。此例没有用户隔离、生产限流或计费管理，仅供本机使用。
