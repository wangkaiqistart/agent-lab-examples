# 单步输出上限与累计用量

工程专题 · [阅读笔记](https://agent.wwkq.top/kb/topics/output-budget/) · [对应源码研究](https://agent.wwkq.top/research/output-budget/)

先读 [实现提示词](prompt.txt)，再对照 [reserve_output.py](reserve_output.py)。

在本目录用 Python 3.12+ 运行 `python3 reserve_output.py`。

预期最后一行输出

    累计 1500｜可预留 900｜用量未知继续占用

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
