# 什么是 AI Agent？

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/task-agent/) · [对应源码研究](https://agent.wwkq.top/research/loop-stop/)

先读 [实现提示词](prompt.txt)，再对照 [review_trace.py](review_trace.py)。

运行 `python3 review_trace.py`

预期最后一行输出

    读取 4 项证据｜缺少测试记录｜写入被拒绝

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在解压后的 `example/` 目录中操作。

建议新建 Python 3.12 虚拟环境，激活后运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

`python3 test_planner.py` 使用预设回复，无需密钥。`python3 actions.py` 在内存中读取、汇总和保存销售数据。`basic_loop.py` 和 `planner_loop.py` 使用文本标记约定，前者主入口会访问外部接口，后者可注入模型替身。联网前需配置 `DEEPSEEK_API_KEY`。

- `example/actions.py`
- `example/command.py`
- `example/basic_loop.py`
- `example/planner_loop.py`
- `example/requirements.txt`
- `example/test_planner.py`
