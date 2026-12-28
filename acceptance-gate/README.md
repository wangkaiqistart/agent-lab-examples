# 第一次通过，第二次取消，能不能写验证通过？

在同一临时工作区反复编辑和测试。把运行前后文件摘要、最后一条记录与交付时的真实文件逐项对齐。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/acceptance-gate/)

相关笔记　[Agent Harness 如何验证一次代码修改](https://agent.wwkq.top/kb/lesson/acceptance-gate/)

## 复现

先分清被测文件的版本与测试发生的时间。把每次修改当成一个新的核对起点。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python evidence.py
python -m unittest discover -v
```

## 从代码里找证据

### 捕获测试前后的现场

[`evidence.py · observe`](evidence.py)　运行前后各读一次真实文件，把内容摘要、退出状态和范围写到一条证据中。

### 只看每个范围最后一次

[`evidence.py · verdict`](evidence.py)　新失败或取消不能被旧通过掩盖。即便测前测后相同，交付时仍要再比较当前内容。

### 核实进程已结束

[`test_evidence.py · test_cancelled`](test_evidence.py)　取消样本等待子进程真正退出，并检查同范围旧证据已经失效。

### 构造退出成功的错误证据

[`test_evidence.py · test_mutation`](test_evidence.py)　测试观察的是旧文件。用钩子在记录完成前改变正文，验证摘要不一致如何阻止通过。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 5 项，关键用例见 [`test_evidence.py`](test_evidence.py)。

```text
done 缺项 []
cancelled 缺项 ['边界']
done 缺项 ['边界']
done 缺项 []
```

## 关键测试

**验证命令退出码为零，文件在验证期间变化，结果还有效吗？**

在命令返回后改写文件。前后摘要不同，验收仍列出缺少的边界验证。只有对当前文件重新执行，缺项才消失。

[查看断言 · `EvidenceTests.test_mutation`](test_evidence.py#L30)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_evidence.EvidenceTests.test_mutation
```

## 换一个条件

先把边界测试跑通，再取消同范围的下一次测试。随后用 after_run 在子进程退出后、计算结束摘要前追加换行。退出码仍为 0，测前测后摘要却不同。

## 验证边界

实际读写临时文件、启动和终止固定测试进程。只核对目标文件和样本约定，未覆盖整个进程树、其他依赖和运行环境。
