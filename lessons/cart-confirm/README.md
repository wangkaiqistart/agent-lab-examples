# 电商 Agent 的加购与结算确认

工程专题 · [阅读笔记](https://agent.wwkq.top/kb/topics/cart-confirm/) · [对应源码研究](https://agent.wwkq.top/research/cart-confirm/)

先读 [实现提示词](prompt.txt)，再对照 [cart_handoff.py](cart_handoff.py)。

在本目录用 Python 3.12+ 运行 `python3 cart_handoff.py`。

预期最后一行输出

    重试仍一件｜改量后旧确认失效｜交接一次

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
