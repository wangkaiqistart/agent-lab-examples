# 报告写出来了，为什么仍然漏了一条 TODO？

给样本工作区再加一条待办，保留原报告。用词法单元和证据集合判断遗漏、虚报与重复。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/code-eval/)

相关笔记　[Codebase Agent 如何交付一次仓库任务](https://agent.wwkq.top/kb/lesson/code-eval/) · [Coding Agent 的代码理解、修改与验证](https://agent.wwkq.top/kb/primer/coding-agent/) · [AI 与工程师的分工](https://agent.wwkq.top/kb/lesson/ai-responsibilities/)

## 复现

先认清注释和字符串的区别。把实际待办逐条列出，再和程序报告核对。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python audit.py
python -m unittest discover -v
```

## 从代码里找证据

### 按语言识别注释

[`audit.py · scan`](audit.py)　Python 字符串里也可能含有 TODO，只有注释才纳入本例范围。每条保留路径、行号和原文。

### 对照全部事实

[`audit.py · accept`](audit.py)　把现场与报告分别转成集合核对缺失和额外项，另查重复，不能用成功写文件代替验收。

### 等量也能漏报

[`test_audit.py · test_same_count_wrong_quote`](test_audit.py)　用一条伪造文本替换正确条目，数量相同，但同时产生一个漏报和一个虚报。

### 坏档为什么不能继续执行？

[`repair.py · valid_checkpoint`](repair.py)　在写文件前核对阶段、余额和历史。布尔值可以参与 Python 的算术，但不能表示剩余次数。

### 写完补丁后恢复

[`repair.py · resume`](repair.py)　运行 python repair.py。检查点记录写入意图，磁盘上的文件决定还需核实什么。恢复时完成回归，读回报告，不重复打补丁。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 14 项，关键用例见 [`test_audit.py`](test_audit.py)。

```text
{'accepted': True, 'unscanned': [], 'missing': [], 'extra': [], 'duplicates': 0}
{'accepted': False, 'unscanned': [], 'missing': [Finding(path='login.py', line=1, quote='# TODO: 核对过期时间')], 'extra': [], 'duplicates': 0}
```

## 关键测试

**报告里的文件、行号和条数都对，原文错了也能交付吗？**

替换同一行的 TODO 文本。验收应失败，缺失和额外记录各有一条。只对比总数会让两个方向的差异相互抵消。

[查看断言 · `AuditTests.test_same_count_wrong_quote`](test_audit.py#L20)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_audit.AuditTests.test_same_count_wrong_quote
```

## 换一个条件

在注释与字符串里各放一个 TODO。比较纯文本搜索和词法分析的结果，然后只上报第一条观察。

## 验证边界

巡检只扫描内存快照的 .py 文件。无法分词就列入 unscanned，分词成功也不能证明代码能运行。修复练习限定在程序创建的临时目录，只有一个写入者，检查点只用于演示恢复和数据校验。

## 同一目录里的扩展练习

- [`python repair.py`](repair.py)　模拟会话到期修复。写文件后中断，重开检查点，补跑回归并核实报告。
