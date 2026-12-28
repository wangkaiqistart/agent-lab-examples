# 把图片、声音和视频变成可核对的记录

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/multimodal/) · [对应源码研究](https://agent.wwkq.top/research/evidence-fields/)

先读 [实现提示词](prompt.txt)，再对照 [media_evidence.py](media_evidence.py)。

在本目录用 Python 3.12+ 运行 `python3 media_evidence.py`。

预期最后一行输出

    证据 3 条｜W17 状态冲突｜待人工复核

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。
