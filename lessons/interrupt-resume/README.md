# LangGraph 与 Agent 编排

Agent 循环与编排 · [阅读笔记](https://agent.wwkq.top/kb/lesson/interrupt-resume/) · [对应源码研究](https://agent.wwkq.top/research/interrupt-resume/)

先读 [实现提示词](prompt.txt)，再对照 [release.py](release.py)。

在本目录用 Python 3.12+ 运行 `python3 release.py`。

预期最后一行输出

    等待 → 批准 → 灰度 → 重试 → 完成

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在 `example/` 目录下新建并激活 Python 3.12 虚拟环境，运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

在 `example/` 运行 `python3 -m unittest -v test_approval`。三项测试覆盖审批顺序、票据重放和修订上限。恢复前先校验工单、版本、修订次数和当前待审角色。

- `example/requirements.txt`
- `example/approval.py`
- `example/test_approval.py`
