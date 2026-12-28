# 结构化输出与自动修复

模型调用与网关 · [阅读笔记](https://agent.wwkq.top/kb/lesson/structured-repair/) · [对应源码研究](https://agent.wwkq.top/research/structured-repair/)

先读 [实现提示词](prompt.txt)，再对照 [repair.py](repair.py)。

在本目录用 Python 3.12+ 运行 `python3 repair.py`。

预期最后一行输出

    修复成功 1 次查询，持续失败 0 次查询

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在 `example/` 目录下新建并激活 Python 3.12 虚拟环境，运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

在 `example/` 运行 `python3 structured_demo.py`，观察工单路由从首次通过到修复、降级和最终失败的四种结果。文末的 `repair.py` 改查退款规则，只保留 `search` 和 `final` 两种动作，便于单独观察查询次数。

- `example/requirements.txt`
- `example/structured_demo.py`
