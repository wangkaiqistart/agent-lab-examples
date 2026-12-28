# 智能体发展简史

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/rule-agent/) · [对应源码研究](https://agent.wwkq.top/research/agent-decisions/)

先读 [实现提示词](prompt.txt)，再对照 [agent_stages.py](agent_stages.py)。

在本目录用 Python 3.12+ 运行 `python3 agent_stages.py`。

预期最后一行输出

    规则 分类｜专家 先核实｜模型 付款异常｜动作 查单｜结果 待同步

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
