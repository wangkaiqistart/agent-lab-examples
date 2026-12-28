# 断开订阅后，接回同一次运行

先从 `demo.ts` 看客户端，再看 `app.py` 的三个 HTTP 入口。生成任务只有一个，浏览器随时可以离开。服务端以单进程内存保存记录。重启后历史会消失，本例没有接入鉴权、外部模型或持久日志，只在本机练习。

## 在本机运行

在这个 `example/` 目录中用 Python 3.12 和 Node.js 24。新建并激活虚拟环境后执行以下命令。首次安装需要访问软件源。

```sh
python3 -m pip install -r requirements.txt
python3 -m pytest -q
node test_client.ts
python3 -m uvicorn app:app --host 127.0.0.1 --port 8000
```

另开终端，进入同一个目录，执行 `node demo.ts`。第一次只接收到序号 1，第二次从序号 2 开始处理，最后收到序号 5。

```text
断开订阅 1 收到
接回同一次运行 5 收到问题：订单到哪了？ run.completed
```

若 8000 已占用，把启动命令改为 `--port 8767`，另一个终端运行 `PORT=8767 node demo.ts`。两端使用同一个空闲端口。

观察服务端日志。应有一次 `POST /v1/runs` 和两次针对同一编号的 `GET /v1/runs/{run_id}/events`。结束后在服务端终端按 Ctrl+C。

## 追踪一个失败

- `model_adapter.py` 把上游的空块、文字、结束原因和用量归一化。把 `stop` 改成 `length`，验证演示无法继续以成功收尾。
- `loop.py` 只允许在首个业务事件前因超时重试一次。`tests/test_codec.py` 对比首段前、首段后和缺结束标记的情况。
- `run_store.py` 先保存事件，再唤醒订阅者。`tests/test_reconnect.py` 检查事件重放和模型调用次数。传输游标从 -1 开始，首个事件是 0。
- `tests/test_cancel.py` 让取消与自然结束竞争。无论在哪一侧先结束，都只保留一个终态。
- `browser.ts` 处理本例的 SSE 子集。`node test_client.ts` 逐字节移动拆分位置，验证跨块中文、重复帧、混入其他运行和缺口恢复。
