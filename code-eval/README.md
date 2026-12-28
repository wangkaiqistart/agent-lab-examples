# 报告写出来了，为什么仍然漏了一条 TODO？

给样本工作区再加一条待办，保留原报告。用词法单元和证据集合判断遗漏、虚报与重复。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/code-eval/)

相关笔记　[Codebase Agent 如何交付一次仓库任务](https://agent.wwkq.top/kb/lesson/code-eval/) · [Coding Agent 的代码理解、修改与验证](https://agent.wwkq.top/kb/primer/coding-agent/) · [AI 与工程师的分工](https://agent.wwkq.top/kb/lesson/ai-responsibilities/)

## 复现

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

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 11 项，关键用例见 [`test_audit.py`](test_audit.py)。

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

只检查内存快照里的 .py 文件。无法分词的文件列入 unscanned，整份报告不能通过。分词成功也不能证明通过语法检查或运行测试。
