# 稠密模型与混合专家模型

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/mixture-of-experts/) · [对应源码研究](https://agent.wwkq.top/research/model-math/)

先读 [实现提示词](prompt.txt)，再对照 [expert_router.py](expert_router.py)。

在本目录用 Python 3.12+ 运行 `python3 expert_router.py`。

预期最后一行输出

    审查、测试｜总量 100｜激活 60

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
