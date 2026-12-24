# 吞吐更高，为什么不一定能再加并发？

从四个输出时刻拆出首字等待、相邻间隔与总耗时，再用三档并发的服务目标选择容量。

## 复现

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python latency.py
python -m unittest discover -v
```

## 从代码里找证据

### 用同一个时钟算间隔

[`latency.py · timing`](latency.py)　首输出相对请求开始测量，后续只比较相邻时刻。最后一个输出之后可能还有协议收尾。

### 看尾部而非均值

[`latency.py · p95`](latency.py)　本例使用最近秩法，对空样本保留未知。不同监控平台的插值口径要另行核对。

### 同时限制三个条件

[`latency.py · capacity`](latency.py)　先判断首输出、完成和错误率，再从合格样本里挑并发最高的一档。未测试的档位不参与推断。

## 如何核对结果

下面是标准输出。另用 [`test_latency.py`](test_latency.py) 核对 4 项测试，诊断日志和测试耗时无需逐字匹配。

```text
{'ttft': 400, 'itl': [50, 80, 50], 'tpot': 60.0, 'e2e': 580}
单次输出 {'ttft': 400, 'itl': [], 'tpot': None, 'e2e': 409}
已测并发中最高合格档 4
```

## 关键测试

**最后一个 Token 在 580 到达，为什么整次请求耗时 600？**

固定到达时刻 400、450、530、580 和结束时刻 600。间隔为 50、80、50，平均为 60。单个 Token 没有间隔，平均值应为空。

[查看断言 · `Latency.test_end_has_overhead`](test_latency.py#L14)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_latency.Latency.test_end_has_overhead
```

## 换一个条件

只保留一个输出时刻，检查平均间隔是否保持未知。把错误率提高到边界值，再看哪一档仍满足要求。

## 验证边界

时刻和压测档位是教学输入。假设每次只到达一个 Token，实际分块不满足此条件时不能推算逐 Token 间隔。
