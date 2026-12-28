# 低代码与全代码的选择

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/low-code/) · [对应源码研究](https://agent.wwkq.top/research/refund-approval/)

先读 [实现提示词](prompt.txt)，再对照 [platform_choice.py](platform_choice.py)。

在本目录用 Python 3.12+ 运行 `python3 platform_choice.py`。

预期最后一行输出

    内部问答 2 个候选｜带审批写入 1 个候选｜新要求待验证

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
