# 按任务选择五种 Agent 设计模式

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/design-patterns/) · [对应源码研究](https://agent.wwkq.top/research/agent-decisions/)

先读 [实现提示词](prompt.txt)，再对照 [pattern_selector.py](pattern_selector.py)。

运行 `python3 pattern_selector.py`

预期最后一行输出

    Tool Use → ReAct → Reflection｜五种模式已覆盖

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在解压后的 `example/` 目录中操作。

建议新建 Python 3.12 虚拟环境，激活后运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

`python3 test_react.py` 用预设动作验证重复拦截、空答案、重新规划和步数上限。其余模块可对照反思、函数调用和多智能体协作。联网调用前再配置相应模型。

- `example/reflection.py`
- `example/function_calling.py`
- `example/react.py`
- `example/planning.py`
- `example/multi_agent.py`
- `example/requirements.txt`
- `example/test_react.py`
