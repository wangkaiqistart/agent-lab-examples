# Sandbox 执行边界

Agent 循环与编排 · [阅读笔记](https://agent.wwkq.top/kb/lesson/workspace/) · [对应源码研究](https://agent.wwkq.top/research/workspace/)

先读 [实现提示词](prompt.txt)，再对照 [export_report.py](export_report.py)。

在本目录用 Python 3.12+ 运行 `python3 export_report.py`。

预期最后一行输出

    导出 2 份，拒绝 5 份，临时目录已回收

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

下载后进入 `example/` 运行 `python3 -m unittest -v`。下面用固定的权限函数和 Mock 客户端做本地演练。

- `example/test_policy.py`
