# DeerFlow 的研究流程与断线恢复

工程专题 · [阅读笔记](https://agent.wwkq.top/kb/topics/replay-window/) · [对应源码研究](https://agent.wwkq.top/research/replay-window/)

先读 [实现提示词](prompt.txt)，再对照 [resume_report.py](resume_report.py)。

在本目录用 Python 3.12+ 运行 `python3 resume_report.py`。

预期最后一行输出

    补回 B 后排除旧规则｜缺少原记录时暂停

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
