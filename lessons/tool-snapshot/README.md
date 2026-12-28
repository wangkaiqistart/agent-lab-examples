# Tool Runtime

工具调用与 MCP · [阅读笔记](https://agent.wwkq.top/kb/lesson/tool-snapshot/) · [对应源码研究](https://agent.wwkq.top/research/tool-snapshot/)

先读 [实现提示词](prompt.txt)，再对照 [tickets.py](tickets.py)。

在本目录用 Python 3.12+ 运行 `python3 tickets.py`。

预期最后一行输出

    旧版执行 1 次，越权和非法参数执行 0 次

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

[配套工程的启动方式与测试说明](example/README.md)

## 配套工程

在 `example/` 目录下新建并激活 Python 3.12 虚拟环境，运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

执行 `python3 tool_runtime_demo.py`，核对每个分支的结果、错误码和处理函数次数。

- `example/tool_runtime_demo.py`
- `example/requirements.txt`
- `example/README.md`
- `example/test_runtime.py`
