# 用 asyncio 并发等待外部服务

Python 应用开发 · [阅读笔记](https://agent.wwkq.top/kb/primer/asyncio/) · [对应源码研究](https://agent.wwkq.top/research/python-basics/)

先读 [实现提示词](prompt.txt)，再对照 [async_pool.py](async_pool.py)。

在本目录用 Python 3.12+ 运行 `python3 async_pool.py`。

预期最后一行输出

    并发峰值 2｜成功 3 次｜失败 1 次

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在 `example/` 目录下新建并激活 Python 3.12 虚拟环境，运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

进入 `example/`，安装依赖后运行 `python3 llm_pool.py`，请求顺序为 A、B、A，返回列表是 A 完成、B 完成。`python3 test_pool.py` 测到并发峰值为 2，连续三次 429 只等两次，取消占用单个名额的任务后还能再次调用。

- `example/llm_pool.py`
- `example/test_pool.py`
- `example/requirements.txt`
