# Mini Chat

从请求校验到事件流的最小本机示例。`echo` 返回用户最后一条消息，`brief` 截取它的前八个 Python 字符。两者都是确定性替身，不使用模型密钥，不向外部服务发送消息。草稿由本进程内存保存，重启即清空。没有账号隔离、限流和持久化，只用虚构文本在本机实验。

## 启动与验收

在 `mini-chat` 目录中使用 Python 3.12。下面为 macOS 或 Linux 命令。

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m uvicorn app:app --host 127.0.0.1 --port 8765
```

另开一个终端，仍在同一个目录运行 `.venv/bin/python check_http.py`。检查程序只访问本机回环地址。端口已被占用时，为服务与检查程序传入同一个新端口，例如 `--port 8766` 和 `check_http.py 8766`。停止服务用 Ctrl+C。

```sh
curl -N http://127.0.0.1:8765/chat/stream \
  -H 'Content-Type: application/json' \
  -d '{"model":"echo","messages":[{"role":"user","content":"周五发版吗"}]}'
```

应依次看到两条 `delta` 和一条 `done`。换成 `/chat` 后检查两段拼接结果。把消息列表改成空数组，应在流开始前得到 422。首段后的超时由 `test_app.py` 注入，断言事件为 `delta → failed`。测试只模拟取消信号，不代表网络断开一定能停止上游工作。

## 可选的容器练习

停止前面的本机服务，再用 `docker compose config --quiet` 检查配置。具备本机容器环境和镜像访问条件时，运行 `docker compose up --build --abort-on-container-exit --exit-code-from check`。健康检查通过后，`check` 通过服务名请求 `api:8000/models`，打印出两个模型名。用 `docker compose down` 清理该项目创建的容器和网络。

## 验证范围

`/health/live` 和 `/health/ready` 在此例中只报告本机适配器。`/drafts` 演示创建与列表，`/drafts/{key}` 演示读取、替换和删除。结构化应用日志只写请求 ID、阶段和计数或状态码，未审计其他基础设施的访问日志。不要把这个单进程、无身份校验的示例公开部署。

本机容器验收时，检查容器通过服务名读回 `echo` 和 `brief`。宿主通过回环端口跑完 `check_http.py`，读到两条文字增量和一次正常完成，拼接结果与普通请求相同。这个结果不代表模型推理性能。
