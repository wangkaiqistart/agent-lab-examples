# Skill 系统与按需加载

多智能体与评测 · [阅读笔记](https://agent.wwkq.top/kb/lesson/skill-trace/) · [对应源码研究](https://agent.wwkq.top/research/skill-trace/)

先读 [实现提示词](prompt.txt)，再对照 [skills.py](skills.py)。

在本目录用 Python 3.12+ 运行 `python3 skills.py`。

预期最后一行输出

    发现 1 项，加载 1 次，模拟读取 2 次，写入请求被拒

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在 `example/` 目录中操作。

运行 `python3 order-list-review/scripts/check_orders.py --source app/orders.py --max-selects 2`，应只查两次。换成 `app/orders_unfixed.py`，或把上限改为 1，进程都应以状态码 1 退出。

- `example/order-list-review/SKILL.md`
- `example/order-list-review/references/report-template.md`
- `example/app/orders_unfixed.py`
- `example/app/orders.py`
- `example/tests/test_orders.py`
- `example/order-list-review/scripts/check_orders.py`
