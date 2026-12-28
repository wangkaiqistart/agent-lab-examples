# 概述

工具调用与 MCP · [阅读笔记](https://agent.wwkq.top/kb/lesson/tools-overview/) · [对应源码研究](https://agent.wwkq.top/research/tool-call-gate/)

先读 [实现提示词](prompt.txt)，再对照 [order_tools.py](order_tools.py)。

在本目录用 Python 3.12+ 运行 `python3 order_tools.py`。

预期最后一行输出

    查到待发货｜越权请求被拒绝｜确认后取消
