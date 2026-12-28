# SSE 分帧与流式响应

HTTP 与数据服务 · [阅读笔记](https://agent.wwkq.top/kb/primer/sse/) · [对应源码研究](https://agent.wwkq.top/research/mini-chat/)

先读 [实现提示词](prompt.txt)，再对照 [proxy_sse.py](proxy_sse.py)。

在本目录用 Python 3.12+ 运行 `python3 proxy_sse.py`。

预期最后一行输出

    任意拆包结果一致｜正文 北京｜中断未记成功

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在 `example/` 目录下新建并激活 Python 3.12 虚拟环境，运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

在 `example/` 运行 `python3 test_stream.py` 核对正常结束和提前断流。运行 `python3 -m uvicorn main:app --host 127.0.0.1 --port 8000` 后，打开 `http://127.0.0.1:8000/`。默认用本地回声生成器，每隔约 100 毫秒交出一个字符，无需密钥。

- `example/main.py`
- `example/client.mjs`
- `example/index.html`
- `example/requirements.txt`
- `example/test_stream.py`
