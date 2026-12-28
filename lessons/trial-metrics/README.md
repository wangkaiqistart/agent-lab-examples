# Agent Eval 与 Trace

多智能体与评测 · [阅读笔记](https://agent.wwkq.top/kb/lesson/trial-metrics/) · [对应源码研究](https://agent.wwkq.top/research/trial-metrics/)

先读 [实现提示词](prompt.txt)，再对照 [score.py](score.py)。

运行 `python3 score.py`

预期最后一行输出

    单次 4/6，至少一次 2/2，全部通过 1/2

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

[配套工程的启动方式与测试说明](example/README.md)

## 配套工程

在解压后的 `example/` 目录中操作。

解压本篇练习包，进入 `example/`。运行 `python3 -m unittest -v` 检查评分器，再运行 `python3 compare.py`。在新生成的 `reports-*/` 目录里对照 `duplicate-v1.json` 与 `duplicate-v2.json`。

- `example/README.md`
- `example/inventory.py`
- `example/trials.py`
- `example/grader.py`
- `example/compare.py`
- `example/test_eval.py`
