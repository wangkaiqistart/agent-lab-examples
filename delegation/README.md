# 订单查询拆给两个人审查，哪些结论能由程序先给出？

在内存 SQLite 里分别核对订单归属、明细完整性与查询次数，再用开始和结束事件计算两个任务真正重叠的时长。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/delegation/)

相关笔记　[Multi-Agent 与 Subagent](https://agent.wwkq.top/kb/lesson/delegation/) · [多智能体与评测复习清单](https://agent.wwkq.top/kb/lesson/evaluation-review/)

## 复现

能看懂简单的 SQL 查询即可。先区分确定的订单事实与需要人工判断的意见。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python orders.py
python -m unittest discover -v
```

## 从代码里找证据

### 准备有辨别力的样本

[`orders.py · fixture`](orders.py)　用户 10 的样本接受 0 到 100 张订单，编号 100～199，首单没有明细。编号 200 留给用户 20。扩大样本前要先重分编号。

### 保留零明细的订单

[`orders.py · list_orders`](orders.py)　查询和联表都以当前用户的订单为起点。左连接产生的空值不能变成一份假明细。

### 按执行记录计数

[`orders.py · measure`](orders.py)　让 SQLite 自己记录 SELECT 语句。对比结果内容相同、成本不同的两条路径。

### 量化实际重叠

[`orders.py · overlap`](orders.py)　从较晚的开始时间算到较早的结束时间。两个任务首尾相接时重叠为零。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 4 项，关键用例见 [`test_orders.py`](test_orders.py)。

```text
3 单，查询 4 → 1 内容相等 True 混入其他订单 False
6 单，查询 7 → 1 内容相等 True 混入其他订单 False
重叠 6 秒
```

## 关键测试

**把逐单查询合成一次查询，会漏掉空订单或混入其他人吗？**

核对第一位用户的三张订单，其中一张明细为空。切换用户后只能看到订单 200。查询次数下降也必须保持结果集合正确。

[查看断言 · `Checks.test_empty_order_and_owner`](test_orders.py#L25)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_orders.Checks.test_empty_order_and_owner
```

## 换一个条件

把订单数依次设为 0、100、101。前两次联表均只查询一次，100 张时最后一张编号为 199。第 101 张会与另一用户撞号，建表前就拒绝。

## 验证边界

实际运行数据库查询，订单为虚构样本。任务起止时间由样本给定，未调用模型，不能据此推出真实并行加速比。
