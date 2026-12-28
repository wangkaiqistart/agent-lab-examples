# 子任务委托与结果验收

多智能体与评测 · [阅读笔记](https://agent.wwkq.top/kb/lesson/review-merge/) · [对应源码研究](https://agent.wwkq.top/research/review-merge/)

先读 [实现提示词](prompt.txt)，再对照 [contract.py](contract.py)。

在本目录用 Python 3.12+ 运行 `python3 contract.py`。

预期最后一行输出

    16 份退回，1 份进入人工复核

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
