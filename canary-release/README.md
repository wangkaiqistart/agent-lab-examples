# 路由已经回滚，为什么还有请求返回新格式？

给稳定组和试点组分配两种响应契约。启动时冻结版本，回切后分别检查在途任务和新任务。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/canary-release/)

相关笔记　[版本管理、灰度与回滚](https://agent.wwkq.top/kb/lesson/canary-release/)

## 复现

先理解同一时间可能有两个版本在服务。区分已经开始的任务和回切后才来的请求。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python release.py
python -m unittest discover -v
```

## 从代码里找证据

### 在入口冻结版本

[`release.py · start`](release.py)　路由是当前策略，已分配运行持有自己的不可变快照。未知分组直接拒绝。

### 根据客户端契约验收

[`release.py · compatible`](release.py)　本例 A 只认小写文本 ready。B 解析 JSON 后应恰好得到 {"status":"ready"}。另一命令行示例的 A 用大写 READY，在这里会被拒绝。

### 先判断兼容性

[`release.py · decision`](release.py)　确定格式不兼容就建议回切。样本量、成功率与尾延迟全部合格才考虑扩大试点。

### 回滚后读回两个版本

[`test_release.py · test_in_flight`](test_release.py)　旧请求仍持有 B，新请求已回到 A。验证旧客户端无法直接读取 B 格式。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 6 项，关键用例见 [`test_release.py`](test_release.py)。

```text
新请求 A A
新请求 A B
新请求 A A
回切前的试点任务 {"status": "ready"} 旧客户端可读 False
```

## 关键测试

**路由已经切回 A，为什么仍有 B 格式的结果返回？**

切换前后各启动一个请求。新请求与 A 兼容，旧请求只与 B 兼容。需要按启动时的版本验收每条在途请求。

[查看断言 · `Canary.test_in_flight`](test_release.py#L18)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_release.Canary.test_in_flight
```

## 换一个条件

保留一个试点请求不结束，先回滚，再让新旧请求各完成一次。用稳定版解析器分别验收，比较时间点的影响。

## 验证边界

在内存里按显式分组切换版本。没有比例分桶、外部客户端、线上流量或自动发布。
