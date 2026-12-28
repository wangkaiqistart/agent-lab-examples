# 部署与可观测性复习清单

部署与可观测性 · [阅读笔记](https://agent.wwkq.top/kb/lesson/operations-review/) · [对应源码研究](https://agent.wwkq.top/research/inference-latency/)

先读 [实现提示词](prompt.txt)，再对照 [rollout_review.py](rollout_review.py)。

在本目录用 Python 3.12+ 运行 `python3 rollout_review.py`。

预期最后一行输出

    试点生成更快，首段却更晚｜暂停放量｜回切复查通过
