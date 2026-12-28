# 工具治理与权限

工具调用与 MCP · [阅读笔记](https://agent.wwkq.top/kb/lesson/refund-approval/) · [对应源码研究](https://agent.wwkq.top/research/refund-approval/)

先读 [实现提示词](prompt.txt)，再对照 [refund.py](refund.py)。

在本目录用 Python 3.12+ 运行 `python3 refund.py`。

预期最后一行输出

    受理记录 1 笔，剩余可退 700 分

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

进入 `example/`，在 Python 3.12 虚拟环境执行 `python -m pip install -r requirements.txt`，再运行 `python tool_governance_demo.py` 和 `python -m pytest -q`。首次安装需要访问软件源。演示和测试在内存完成，不连接模型、支付或命令执行服务。

- `example/requirements.txt`
- `example/tool_governance_demo.py`
- `example/tests/test_tool_governance.py`
