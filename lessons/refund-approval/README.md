# 工具治理与权限

工具调用与 MCP · [阅读笔记](https://agent.wwkq.top/kb/lesson/refund-approval/) · [对应源码研究](https://agent.wwkq.top/research/refund-approval/)

先读 [实现提示词](prompt.txt)，再对照 [refund.py](refund.py)。

运行 `python3 refund.py`

预期最后一行输出

    受理记录 1 笔，剩余可退 700 分

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
