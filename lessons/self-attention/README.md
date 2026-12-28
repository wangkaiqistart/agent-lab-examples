# Transformer 与自注意力

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/self-attention/) · [对应源码研究](https://agent.wwkq.top/research/model-math/)

先读 [实现提示词](prompt.txt)，再对照 [attention_row.py](attention_row.py)。

在本目录用 Python 3.12+ 运行 `python3 attention_row.py`。

预期最后一行输出

    权重和 1.00｜最高 猫 → 老鼠｜未来位置 0.00

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
