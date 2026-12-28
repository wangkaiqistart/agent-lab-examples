# 换了工具版本，旧请求会执行哪一份定义？

模型看到了 v1，等它填完天气参数时默认路由已经切到 v2。检查何时可以保留旧版本，何时必须立即拒绝。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/tool-snapshot/)

相关笔记　[Tool Runtime](https://agent.wwkq.top/kb/lesson/tool-snapshot/)

## 复现

先理解字典里的键如何指向处理函数。注意旧任务持有的是哪一版定义。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python registry.py
python -m unittest discover -v
```

## 从代码里找证据

### 固定本轮定义

[`registry.py · snapshot`](registry.py)　复制当前路由选择的冻结对象。只读代理包住新映射，后续切流不修改旧视图。

### 读实时策略

[`registry.py · invoke`](registry.py)　执行时重查开关和权限。处理器普通异常返回原编号、HANDLER_ERROR 和空结果，任务取消继续向外传播。

### 让新旧处理器返回不同温度

[`test_registry.py · test_version_selects_the_original_handler`](test_registry.py)　保留旧视图，给新版处理器设置 30℃。旧视图仍返回 27℃，两个处理器各执行一次。

### 区分调用前后

[`test_registry.py · test_six_failures`](test_registry.py)　只检查错误类型会遗漏一次已经发生的操作。测试统计每个分支里处理器新增的调用次数。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 6 项，关键用例见 [`test_registry.py`](test_registry.py)。

```text
('c7', 'OK', {'version': '1.0.0', 'temp': 27})
('c7', 'OK', {'version': '2.0.0', 'temp': 27})
('c7', 'TOOL_DISABLED', None)
```

## 关键测试

**工具升级为 v2 后，旧请求会被静默改写吗？**

保留旧快照再注册新定义。旧视图读到 v1，重新取快照读到 v2，直接改写旧视图会抛出 TypeError。

[查看断言 · `SnapshotTests.test_stable`](test_registry.py#L28)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_registry.SnapshotTests.test_stable
```

## 换一个条件

先保存快照，再修改路由。用相同参数依次请求旧快照和新快照，最后关闭开关并重试旧快照。

## 验证边界

演示的两个版本都返回 27℃，测试再用不同处理器分别返回 27℃ 和 30℃。参数协议相同。真正执行了本机协程和超时取消，停用开关只在进入处理器前检查。
