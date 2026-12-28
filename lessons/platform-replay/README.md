# 生产级 Agent 平台

部署与可观测性 · [阅读笔记](https://agent.wwkq.top/kb/lesson/platform-replay/) · [对应源码研究](https://agent.wwkq.top/research/platform-replay/)

先读 [实现提示词](prompt.txt)，再对照 [platform.py](platform.py)。

在本目录用 Python 3.12+ 运行 `python3 platform.py`。

预期最后一行输出

    一次成功共计 7 分，越权请求调用 0 次

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
