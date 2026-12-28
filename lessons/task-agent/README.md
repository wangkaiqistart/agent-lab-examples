# 什么是 AI Agent？

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/task-agent/) · [对应源码研究](https://agent.wwkq.top/research/loop-stop/)

先读 [实现提示词](prompt.txt)，再对照 [review_trace.py](review_trace.py)。

在本目录用 Python 3.12+ 运行 `python3 review_trace.py`。

预期最后一行输出

    读取 4 项证据｜缺少测试记录｜写入被拒绝

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在 `example/` 目录下新建并激活 Python 3.12 虚拟环境，运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

解压后进入 `example/`。运行 `python3 actions.py` 检查销售额合计和通知授权，再运行 `python3 basic_loop.py` 查看两次调用的轨迹。`python3 test_planner.py` 验证规划版的成功与失败路径。这三条命令都无需模型密钥。

- `example/actions.py`
- `example/command.py`
- `example/basic_loop.py`
- `example/planner_loop.py`
- `example/requirements.txt`
- `example/test_planner.py`
