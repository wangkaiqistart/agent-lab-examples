# Harness 插件的注册与卸载

工具调用与 MCP · [阅读笔记](https://agent.wwkq.top/kb/lesson/plugin-lifecycle/) · [对应源码研究](https://agent.wwkq.top/research/plugin-lifecycle/)

先读 [实现提示词](prompt.txt)，再对照 [plugins.py](plugins.py)。

在本目录用 Python 3.12+ 运行 `python3 plugins.py`。

预期最后一行输出

    监听器尝试 2 次，工具撤销 1 次
