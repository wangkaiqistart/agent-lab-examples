# 镜像、容器与 Dockerfile

容器与服务运维 · [阅读笔记](https://agent.wwkq.top/kb/primer/dockerfile/) · [对应源码研究](https://agent.wwkq.top/research/mini-chat/)

先读 [实现提示词](prompt.txt)，再对照 [image_plan.py](image_plan.py)。

在本目录用 Python 3.12+ 运行 `python3 image_plan.py`。

预期最后一行输出

    8080 → 8000｜规则卷只读｜数据卷可写

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
