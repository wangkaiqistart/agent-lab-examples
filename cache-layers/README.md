# 缓存命中了，为什么还会读三次正文？

给编码、召回、重排、读取和生成分别计数。改变租户、权限版本与语料版本，检查命中范围，再单独比较合批与并发。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/cache-layers/)

相关笔记　[性能与成本优化](https://agent.wwkq.top/kb/lesson/cache-layers/)

## 复现

先了解缓存键和失效条件。每次只改变租户、权限或语料版本中的一项。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python cache.py
python -m unittest discover -v
```

## 从代码里找证据

### 固定缓存边界

[`cache.py · Scope`](cache.py)　用不可变对象记录租户、可见范围、语料和策略版本。实际授权检查要独立于缓存命中。

### 区分跳过了哪一层

[`cache.py · ask`](cache.py)　候选命中后仍要读原文。正文命中只省去读取。生成在三个实验里都发生一次。

### 用同一批请求对照调度

[`cache.py · schedule`](cache.py)　先排 40 条后台工作，再排 4 条独立的交互请求，每批占用 15 + 5 × 条数个假定时间单位。返回批次数、全部任务完成时刻及四次交互各自的完成时刻。

### 命中后撤销读取许可

[`test_cache.py · test_revoke`](test_cache.py)　预热缓存后撤回权限，调用必须在读取缓存前终止，即使版本字符串保持不变。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 5 项，关键用例见 [`test_cache.py`](test_cache.py)。

```text
embed 第二次 {'body': 3, 'generate': 1, 'rank': 1, 'retrieve': 1}
retrieve 第二次 {'body': 3, 'generate': 1}
body 第二次 {'embed': 2, 'generate': 1, 'rank': 1, 'retrieve': 1}
批量 1 并发 1 (44, 880, [820, 840, 860, 880])
批量 8 并发 1 (9, 355, [295, 315, 335, 355])
批量 8 并发 4 (9, 110, [75, 75, 75, 95])
```

## 关键测试

**权限撤销前已经预热缓存，再查同一个问题会返回旧正文吗？**

保留相同作用域、问题和热缓存，仅关闭当前授权。再次调用必须抛出 PermissionError，证明命中缓存也不能绕过权限检查。

[查看断言 · `Cache.test_revoke`](test_cache.py#L20)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_cache.Cache.test_revoke
```

## 换一个条件

把批量设为 8，比较 1 个和 4 个工位。四个工位时最后一次交互在 95 结束，整批工作到 110 才完成。这里只是固定提交顺序，不能推定线上请求的优先级。

## 验证边界

计数来自本地替身，调度使用固定成本的虚拟时钟。未访问在线服务，不能据此换算服务端缓存命中或真实金额。
