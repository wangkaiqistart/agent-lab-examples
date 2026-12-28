# 吞吐更高，为什么不一定能再加并发？

从四个输出时刻拆出首字等待、相邻间隔与总耗时，再用三档并发的服务目标选择容量。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/inference-latency/)

相关笔记　[模型服务与推理部署](https://agent.wwkq.top/kb/lesson/inference-latency/) · [部署与可观测性复习清单](https://agent.wwkq.top/kb/lesson/operations-review/)

## 复现

会读时间戳并计算时间差即可。先标出请求开始、首次输出和最后一次输出。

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

[`latency.py · capacity`](latency.py)　本实验要求首输出不超过 1000 毫秒、完成不超过 10000 毫秒，错误率严格低于 1%。只比较测过的合格档位。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 8 项，关键用例见 [`test_latency.py`](test_latency.py)。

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

把并发 4 的错误率调成 1%，最高合格档降到 2。再只保留首个输出时刻，平均间隔为 None，不能填 0。

## 验证边界

时刻和压测档位是教学输入。假设每次只到达一个 Token，实际分块不满足此条件时不能推算逐 Token 间隔。
