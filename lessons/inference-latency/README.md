# 模型服务与推理部署

部署与可观测性 · [阅读笔记](https://agent.wwkq.top/kb/lesson/inference-latency/) · [对应源码研究](https://agent.wwkq.top/research/inference-latency/)

先读 [实现提示词](prompt.txt)，再对照 [capacity.py](capacity.py)。

在本目录用 Python 3.12+ 运行 `python3 capacity.py`。

预期最后一行输出

    合格的最高并发为 4

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
