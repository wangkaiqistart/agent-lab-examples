# LLM 统一模型调用服务

模型调用与网关 · [阅读笔记](https://agent.wwkq.top/kb/lesson/model-service/) · [对应源码研究](https://agent.wwkq.top/research/model-service/)

先读 [实现提示词](prompt.txt)，再对照 [gateway.py](gateway.py)。

运行 `python3 gateway.py`

预期最后一行输出

    v3 → backup，累计用量 15

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在解压后的 `example/` 目录中操作。

建议新建 Python 3.12 虚拟环境，激活后运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

- `example/contracts.py`
- `example/requirements.txt`
- `example/test_registry.py`
- `example/prompts.py`
