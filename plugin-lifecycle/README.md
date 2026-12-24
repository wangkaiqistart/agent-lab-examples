# 插件卸载报错后，注册表里还剩什么？

加载中途失败和清理中途失败，都可能让下次启动碰到重名。给每次登记配一项撤销，再故意让中间一项失败。

## 复现

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python plugins.py
python -m unittest discover -v
```

## 从代码里找证据

### 成功时立即登记撤销

[`plugins.py · register`](plugins.py)　注册名称之前检查冲突，用闭包保留本次取得的资源，避免错误删除后来者。

### 处理半完成的加载

[`plugins.py · load`](plugins.py)　插件的初始化函数可能在返回之前抛错，所以宿主必须在调用它之前准备好清理清单。

### 失败后保留所有权

[`plugins.py · unload`](plugins.py)　清理按相反顺序执行，逐项收集异常。只把没完成的项留给下一次调用。

### 核对真实的清理次序

[`test_plugins.py · test_retry_only_failed`](test_plugins.py)　让中间的回调报错，观察前后两个资源均已释放，再重试剩下的一项。

## 如何核对结果

下面是标准输出。另用 [`test_plugins.py`](test_plugins.py) 核对 3 项测试，诊断日志和测试耗时无需逐字匹配。

```text
清理 C B A 错误 1 工具 []
清理 C B A B 错误 0 工具 []
```

## 关键测试

**清理 B 失败后，重试会把已清理的 A 和 C 再执行一遍吗？**

核对完整顺序为 C、B、A、B。重试只运行失败项，最后同时检查清理队列与工具表都为空。

[查看断言 · `PluginTests.test_retry_only_failed`](test_plugins.py#L14)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_plugins.PluginTests.test_retry_only_failed
```

## 换一个条件

让 B 第一次清理时抛错，第二次再试。确认 C 和 A 不会重复清理，B 的所有权仍可追踪。

## 验证边界

本机同步注册表，清理动作需要支持重试。没有管理正在执行的协程、其他进程的旧快照或第三方框架。
