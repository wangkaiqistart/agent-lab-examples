# Skill 系统与按需加载

多智能体与评测 · [阅读笔记](https://agent.wwkq.top/kb/lesson/skill-trace/) · [对应源码研究](https://agent.wwkq.top/research/skill-trace/)

先读 [实现提示词](prompt.txt)，再对照 [skills.py](skills.py)。

运行 `python3 skills.py`

预期最后一行输出

    发现 1 项，加载 1 次，实际读 2 次，写 0 次

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在解压后的 `example/` 目录中操作。

执行 `python3 order-list-review/scripts/check_orders.py --source app/orders.py --max-selects 2`。同时观察返回的订单范围、明细和查询次数。

- `example/order-list-review/SKILL.md`
- `example/order-list-review/references/report-template.md`
- `example/order-list-review/scripts/check_orders.py`
- `example/app/orders.py`
