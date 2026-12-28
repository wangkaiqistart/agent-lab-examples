# LLM、上下文与工具如何配合

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/tool-context/) · [对应源码研究](https://agent.wwkq.top/research/agent-decisions/)

先读 [实现提示词](prompt.txt)，再对照 [issue_window.py](issue_window.py)。

在本目录用 Python 3.12+ 运行 `python3 issue_window.py`。

预期最后一行输出

    前七天 1｜近七天 2｜新增数量上升

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在 `example/` 目录下新建并激活 Python 3.12 虚拟环境，运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

`python3 test_agent.py` 用固定响应验证正常收尾、截断、禁用工具、错误格式和重复动作。对照 `used` 和 `trace`，检查工具是否真的执行过。

- `example/requirements.txt`
- `example/test_agent.py`
- `example/agent.py`
- `example/strict_json.py`
