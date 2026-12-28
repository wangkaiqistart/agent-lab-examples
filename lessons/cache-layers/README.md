# 性能与成本优化

部署与可观测性 · [阅读笔记](https://agent.wwkq.top/kb/lesson/cache-layers/) · [对应源码研究](https://agent.wwkq.top/research/cache-layers/)

先读 [实现提示词](prompt.txt)，再对照 [batch.py](batch.py)。

在本目录用 Python 3.12+ 运行 `python3 batch.py`。

预期最后一行输出

    输入 4 项，计算 3 次，峰值 2

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
