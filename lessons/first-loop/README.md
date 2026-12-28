# 第一个 Agent 循环

模型调用与网关 · [阅读笔记](https://agent.wwkq.top/kb/lesson/first-loop/) · [对应源码研究](https://agent.wwkq.top/research/first-loop/)

先读 [实现提示词](prompt.txt)，再对照 [weather_loop.py](weather_loop.py)。

在本目录用 Python 3.12+ 运行 `python3 weather_loop.py`。

预期最后一行输出

    北京 22℃｜连续请求已停止

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在 `example/` 中运行 `python3 agent_loop_demo.py`。默认用预设回复，看到两轮事件和“北京，晴，27 ℃。”即可。在线分支另需安装 `openai` 并核对账号支持的模型，可能产生费用。只发送示例数据。

- `example/agent_loop_demo.py`
