# 按任务选择五种 Agent 设计模式

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/design-patterns/) · [对应源码研究](https://agent.wwkq.top/research/agent-decisions/)

先读 [实现提示词](prompt.txt)，再对照 [pattern_selector.py](pattern_selector.py)。

在本目录用 Python 3.12+ 运行 `python3 pattern_selector.py`。

预期最后一行输出

    Tool Use → ReAct → Reflection｜五种模式已覆盖

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在 `example/` 目录下新建并激活 Python 3.12 虚拟环境，运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

进入 `example/`，运行 `python3 test_react.py`。五个模块使用预设回复和本地工具。两种工具调用共用 `strict_json.py` 检查参数。线程池实际运行，测试让一个角色保持等待，把协调者的等待上限设为 0.05 秒，确认它记下缺项并跳过合并。没有请求在线模型或天气服务。

- `example/reflection.py`
- `example/function_calling.py`
- `example/react.py`
- `example/planning.py`
- `example/multi_agent.py`
- `example/requirements.txt`
- `example/test_react.py`
- `example/strict_json.py`
