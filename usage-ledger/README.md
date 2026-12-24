# 一次重试和一次重复上报怎么算费用？

同一任务尝试两次，收到四条回执。分开统计任务、尝试和已知金额，找出什么时候可以给出总数。

## 复现

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python usage_ledger.py
python -m unittest discover -v
```

## 从代码里找证据

### 先问这条记录代表什么

[`usage_ledger.py · Receipt`](usage_ledger.py)　同一个任务 R7 先后发起 A 和 B 两次调用。A 超时时尚不知道费用，B 的第二次投递仍然是那次 B。

### 同一笔尝试只认一次金额

[`usage_ledger.py · accept`](usage_ledger.py)　按租户、任务、尝试三个字段定位。允许未知补成已知，忽略同值重送，遇到两个不同的已知金额则停止并要求核对。

### 已知小计与总数分开

[`usage_ledger.py · report`](usage_ledger.py)　B 已知 700，A 还没结算，总数保持未知。A 的 300 到达后才可报告 1,000 微美元。

### 改变回执到达顺序

[`test_usage_ledger.py · test_reordering`](test_usage_ledger.py)　四条记录里有两条相同，去重后共有十二种到达顺序。每种都只统计两次尝试，迟到的未知值也不能覆盖已结算的金额。

## 如何核对结果

下面是标准输出。另用 [`test_usage_ledger.py`](test_usage_ledger.py) 核对 9 项测试，诊断日志和测试耗时无需逐字匹配。

```text
A new 已知 0 未知 1
B new 已知 700 未知 1
B ignored 已知 700 未知 1
A settled 已知 1000 未知 0
1 个任务 2 次尝试 1000 微美元
```

## 关键测试

**一次尝试未结算，另一次已知是 700，能把 700 当总额吗？**

记录 A 的未知费用与 B 的已知费用。已知小计为 700 微美元，待结算次数为一，总额保持未知。补齐回执之前不能把未知记成零。

[查看断言 · `LedgerTests.test_unknown_is_not_free`](test_usage_ledger.py#L45)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_usage_ledger.LedgerTests.test_unknown_is_not_free
```

## 换一个条件

把 A 的迟到金额从 300 改成显式零值和缺失值，比较两次账单的可结算状态。

## 验证边界

仅处理一笔尝试的最终金额，单位是微美元。没有真实扣费、并发入账、增量账单或跨币种换算。实付金额需要另行对账。
