# 版本管理、灰度与回滚

部署与可观测性 · [阅读笔记](https://agent.wwkq.top/kb/lesson/canary-release/) · [对应源码研究](https://agent.wwkq.top/research/canary-release/)

先读 [实现提示词](prompt.txt)，再对照 [rollout.py](rollout.py)。

在本目录用 Python 3.12+ 运行 `python3 rollout.py`。

预期最后一行输出

    在途任务保留 v2，新任务恢复 v1

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
