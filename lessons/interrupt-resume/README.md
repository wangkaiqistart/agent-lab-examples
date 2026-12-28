# LangGraph 与 Agent 编排

Agent 循环与编排 · [阅读笔记](https://agent.wwkq.top/kb/lesson/interrupt-resume/) · [对应源码研究](https://agent.wwkq.top/research/interrupt-resume/)

先读 [实现提示词](prompt.txt)，再对照 [release.py](release.py)。

运行 `python3 release.py`

预期最后一行输出

    等待 → 批准 → 灰度 → 重试 → 完成

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
