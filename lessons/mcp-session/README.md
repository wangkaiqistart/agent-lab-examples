# MCP 协议

工具调用与 MCP · [阅读笔记](https://agent.wwkq.top/kb/lesson/mcp-session/) · [对应源码研究](https://agent.wwkq.top/research/mcp-session/)

先读 [实现提示词](prompt.txt)，再对照 [host.py](host.py)。

在本目录用 Python 3.12+ 运行 `python3 host.py`。

预期最后一行输出

    本地拒绝 0 次远调，成功与业务失败共 2 次

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

[配套工程的启动方式与测试说明](example/README.md)

## 配套工程

在 `example/` 目录下新建并激活 Python 3.12 虚拟环境，运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

在 `example/` 运行 `python3 host.py`，再运行 `python3 -m unittest -v`。第一条命令通过本机标准输入输出连接另一个进程。第二条用预设回执验证模型接口和调用顺序。两者默认都跳过真实模型。

- `example/server.py`
- `example/host.py`
- `example/requirements.txt`
- `example/README.md`
- `example/test_host.py`
- `example/strict_json.py`
