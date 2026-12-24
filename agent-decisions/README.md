# 什么时候该继续查，什么时候应该把问题交回用户？

把补问、检索、重试和交付拆成小函数。让两个不同入口复用同一组判定，比较候选排名与可交付结论。

## 复现

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python decisions.py
python -m unittest discover -v
```

## 从代码里找证据

### 缺少事实时先补问

[`shipping.py · next_step`](shipping.py)　只知道仓库与库存，仍然缺少目的地。明确不能次日达和暂时未知也需要区分。

### 分数决定阅读次序

[`tickets.py · rank`](tickets.py)　两个二维向量来自人工设定，点积最高的材料仍需核对实际票种。

### 限制可走的下一条路

[`choose.py · choose`](choose.py)　先看票种和证据，再看是否还有重写预算和可用来源。冲突不靠反复搜索自动消失。

### 分别处理超时和缺失

[`delivery.py · decide`](delivery.py)　仅当未核验项都明确超时且还有预算才重试，其他情况保留草稿。

## 如何核对结果

下面是标准输出。另用 [`test_decisions.py`](test_decisions.py) 核对 3 项测试，诊断日志和测试耗时无需逐字匹配。

```text
配送 ask_region
候选 ['r1', 'r2'] 证据冲突 conflict
验收 ('retry', ['C']) ('draft', ['C'])
```

## 关键测试

**只差一项检查时，超时能否算作已经完成？**

A、B 已核实，缺 C 时只生成草稿。C 超时且仍有预算时只重试 C，补齐 C 的核实记录后才允许发布。

[查看断言 · `DecisionTests.test_timeout`](test_decisions.py#L29)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_decisions.DecisionTests.test_timeout
```

## 换一个条件

把一项超时改成完全没有记录，再把剩余预算提高到两次。确认有预算也不能据此断言可以安全重试。

## 验证边界

物流、票种与审核任务是独立的教学输入。只运行确定性规则，未连接外部低代码平台或让模型自主操作。
