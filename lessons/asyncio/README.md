# 用 asyncio 并发等待外部服务

Python 应用开发 · [阅读笔记](https://agent.wwkq.top/kb/primer/asyncio/) · [对应源码研究](https://agent.wwkq.top/research/python-basics/)

先读 [实现提示词](prompt.txt)，再对照 [async_pool.py](async_pool.py)。

运行 `python3 async_pool.py`

预期最后一行输出

    并发峰值 2｜成功 3 次｜失败 1 次

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在解压后的 `example/` 目录中操作。

建议新建 Python 3.12 虚拟环境，激活后运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

`python3 llm_pool.py` 用 HTTPX 的 MockTransport 返回一次限流和两次成功，确认两个任务共发出三次请求。

- `example/llm_pool.py`
- `example/requirements.txt`
