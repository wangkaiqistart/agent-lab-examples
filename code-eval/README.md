# 报告写出来了，为什么仍然漏了一条 TODO？

给样本工作区再加一条待办，保留原报告。用词法单元和证据集合判断遗漏、虚报与重复。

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

下面是标准输出。另用 [`test_audit.py`](test_audit.py) 核对 5 项测试，诊断日志和测试耗时无需逐字匹配。

```text
{'accepted': True, 'missing': [], 'extra': [], 'duplicates': 0}
{'accepted': False, 'missing': [Finding(path='login.py', line=1, quote='# TODO: 核对过期时间')], 'extra': [], 'duplicates': 0}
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

仅扫描示例提供的 Python 文件内容，使用内存样本。可以验证位置与原文，无法自动判断建议是否真正消除风险。
