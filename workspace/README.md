# 测试通过了，报告就可以交付吗？

临时目录内运行一个固定的 Python 测试。分别检查退出码、预期报告、读取范围和环境回收。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/workspace/)

相关笔记　[Sandbox 执行边界](https://agent.wwkq.top/kb/lesson/workspace/)

## 复现

会看进程的退出码和相对路径即可。注意示例在临时目录中运行测试。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python workspace.py
python -m unittest discover -v
```

## 从代码里找证据

### 把执行范围固定下来

[`workspace.py · execute`](workspace.py)　只接受预设模式，运行经过审阅的脚本。子进程的成功只写入执行结果，不提前宣布交付。

### 独立验收产物

[`workspace.py · read_report`](workspace.py)　只检查固定文件，拒绝链接、过大的报告和不符合约定的内容。成功退出不能代替这次回读。

### 制造一个不完整的成功

[`worker.py · main`](worker.py)　正常计算始终通过，报告是否写出由样本控制，用于定位不同失败阶段。

### 检查失败后仍能回收

[`test_workspace.py · test_missing`](test_workspace.py)　测试不止查异常，还检查临时目录确实移除。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 6 项，关键用例见 [`test_workspace.py`](test_workspace.py)。

```text
ok {'exit': 0, 'export': 'accepted', 'removed': True}
skip {'exit': 0, 'export': 'missing', 'removed': True}
malformed {'exit': 0, 'export': 'invalid', 'removed': True}
fail {'exit': 1, 'export': 'not_run', 'removed': True}
```

## 关键测试

**进程正常退出却没有报告，执行环境算交付成功吗？**

跳过报告生成，退出码为零但导出结果为 missing，临时目录仍要回收。再提供一份损坏报告，导出结果应改为 invalid。

[查看断言 · `WorkspaceTests.test_missing`](test_workspace.py#L18)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_workspace.WorkspaceTests.test_missing
```

## 换一个条件

让测试正常结束但略过报告输出，再让它输出格式错误的报告。检查三种情况下执行、导出和清理的状态。

## 验证边界

研究实验只接收 report.json，最多 4096 字节，只含布尔字段 passed 且值为真。单文件练习另用 reports/result.json，最多 1024 字节，提取 passed 和 failed 两个计数。这里只执行固定脚本，临时目录和 Python 隔离模式不提供系统级隔离。
