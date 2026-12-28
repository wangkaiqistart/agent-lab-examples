# Sandbox 执行边界

Agent 循环与编排 · [阅读笔记](https://agent.wwkq.top/kb/lesson/workspace/) · [对应源码研究](https://agent.wwkq.top/research/workspace/)

先读 [实现提示词](prompt.txt)，再对照 [export_report.py](export_report.py)。

运行 `python3 export_report.py`

预期最后一行输出

    导出 1 份，拒绝 4 份，临时目录已回收

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
