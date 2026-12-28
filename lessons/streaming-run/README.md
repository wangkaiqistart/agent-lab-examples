# Streaming 流式输出

模型调用与网关 · [阅读笔记](https://agent.wwkq.top/kb/lesson/streaming-run/) · [对应源码研究](https://agent.wwkq.top/research/streaming-run/)

先读 [实现提示词](prompt.txt)，再对照 [events.py](events.py)。

在本目录用 Python 3.12+ 运行 `python3 events.py`。

预期最后一行输出

    补发 [2, 3]，合并得到 订单

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

[配套工程的启动方式与测试说明](example/README.md)

## 配套工程

在 `example/` 按 `README.md` 安装依赖。运行 `python3 -m pytest -q` 和 `node test_client.ts`。用 `python3 -m uvicorn app:app --host 127.0.0.1 --port 8000` 启动服务，另开终端在同一目录执行 `node demo.ts`。若端口已占用，服务端改用 `--port 8767`，客户端同步改为 `PORT=8767 node demo.ts`。

- `example/README.md`
- `example/requirements.txt`
- `example/package.json`
- `example/app.py`
- `example/model_adapter.py`
- `example/events.py`
- `example/run_store.py`
- `example/loop.py`
- `example/browser.ts`
- `example/demo.ts`
- `example/test_client.ts`
- `example/tests/test_codec.py`
- `example/tests/test_cancel.py`
- `example/tests/test_reconnect.py`
