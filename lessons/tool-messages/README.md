# 用消息角色串起一轮工具调用

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/tool-messages/) · [对应源码研究](https://agent.wwkq.top/research/chat-history/)

先读 [实现提示词](prompt.txt)，再对照 [message_pairs.py](message_pairs.py)。

在本目录用 Python 3.12+ 运行 `python3 message_pairs.py`。

预期最后一行输出

    北京 27 ℃｜上海 29 ℃｜乱序回填正确

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在 `example/` 目录下新建并激活 Python 3.12 虚拟环境，运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

`python3 test_budget.py` 用固定计数器验证消息配对和预算不足。`trace_messages.py` 使用真实分词器，首次加载词表可能需要联网。

- `example/trace_messages.py`
- `example/requirements.txt`
- `example/test_budget.py`
- `example/budget.py`
- `example/strict_json.py`
