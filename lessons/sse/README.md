# SSE 分帧与流式响应

HTTP 与数据服务 · [阅读笔记](https://agent.wwkq.top/kb/primer/sse/) · [对应源码研究](https://agent.wwkq.top/research/mini-chat/)

先读 [实现提示词](prompt.txt)，再对照 [proxy_sse.py](proxy_sse.py)。

运行 `python3 proxy_sse.py`

预期最后一行输出

    任意拆包结果一致｜正文 北京｜中断未记成功

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在解压后的 `example/` 目录中操作。

建议新建 Python 3.12 虚拟环境，激活后运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

运行 `python3 test_stream.py`，通过 MockTransport 分别检查完整响应和提前断流。实际转发需要单独配置上游访问权限。浏览器端的分帧逻辑在 `client.mjs`。服务端用 HTTPX 拆行，浏览器示例与下方单文件练习只处理 LF、CRLF 两种换行。

- `example/main.py`
- `example/client.mjs`
- `example/requirements.txt`
- `example/test_stream.py`
