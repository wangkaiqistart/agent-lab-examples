# 第一个 Agent 循环

模型调用与网关 · [阅读笔记](https://agent.wwkq.top/kb/lesson/first-loop/) · [对应源码研究](https://agent.wwkq.top/research/first-loop/)

先读 [实现提示词](prompt.txt)，再对照 [weather_loop.py](weather_loop.py)。

运行 `python3 weather_loop.py`

预期最后一行输出

    北京 22℃｜连续请求已停止

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在解压后的 `example/` 目录中操作。

- `example/agent_loop_demo.py`
