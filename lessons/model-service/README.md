# LLM 统一模型调用服务

模型调用与网关 · [阅读笔记](https://agent.wwkq.top/kb/lesson/model-service/) · [对应源码研究](https://agent.wwkq.top/research/model-service/)

先读 [实现提示词](prompt.txt)，再对照 [gateway.py](gateway.py)。

在本目录用 Python 3.12+ 运行 `python3 gateway.py`。

预期最后一行输出

    v3 → backup，累计用量 15

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

进入 `example/`，安装 `requirements.txt` 中的依赖后运行 `python3 test_registry.py`。预期最后一行是“默认版本 v2，当前运行仍用 v1，模板与请求校验通过”。它没有启动 HTTP 服务，没有写数据库。

- `example/contracts.py`
- `example/requirements.txt`
- `example/test_registry.py`
- `example/prompts.py`
