# 窗口缩小后，引用还指向原来的证据吗？

从五条候选中选出运维部的有效规则，改变预算，观察同一份证据从第二条变成第一条。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/citation-budget/)

相关笔记　[RAG 检索与重排](https://agent.wwkq.top/kb/lesson/retrieval-rank/) · [Context Engineering · 上下文工程](https://agent.wwkq.top/kb/lesson/context-pack/)

## 复现

先区分召回的候选和真正发给模型的证据。关注裁剪前后的引用编号。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python citation_budget.py
python -m unittest discover -v
```

## 从代码里找证据

### 先排除容易误选的候选

[`citation_budget.py · sample`](citation_budget.py)　最高优先级的 30 分钟属于开发部，另一份 30 分钟已经过期。两条都不能用来解释运维部 v2。

### 先给必需规则留位置

[`citation_budget.py · select`](citation_budget.py)　窗口 100，预留 40。规则用掉 40，余下 20 可以放入口文件。缩到 80 只能保留规则，缩到 79 时连规则也放不下。

### 根据最终输入重新编号

[`citation_budget.py · render`](citation_budget.py)　选择时先保规则，呈现时还原顺序。原本在第二条的 ops.md 缩到 80 后排第一，旧答案不能直接复用。

### 分别检查编号和数字

[`citation_budget.py · verify`](citation_budget.py)　窗口 100 时，10 分钟配第二条通过，改成 30 分钟得到 unsupported。指向第三条则在核对数字之前就被拒绝。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 11 项，关键用例见 [`test_citation_budget.py`](test_citation_budget.py)。

```text
ready 60 单位
[1] entry.py 登录入口调用过期检查。
[2] ops.md 运维部会话有效期为 10 分钟。
10 [2] supported
30 [2] unsupported
10 [3] out_of_range
窗口缩到 79 too_large
```

## 关键测试

**一条依据足以支持结论，再附一个无关编号会更好吗？**

回答 10 时单引第 2 条得到支持，增加第 1 条后应被拒绝。把数值改成 30 也会失败。要求逐条核查每个引用。

[查看断言 · `CitationTests.test_number_not_enough`](test_citation_budget.py#L64)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_citation_budget.CitationTests.test_number_not_enough
```

## 换一个条件

把窗口从 100 调到 80，仅剩一条制度。此时 verify(rows, 10, [1]) 返回 supported，旧编号 [2] 返回 out_of_range。再降至 79，连制度也装不下。

## 验证边界

候选、适用范围和时长由样本给定，成本是教学数值。未运行分词器、检索服务或语言模型，单个字段的匹配不能判断整段话是否成立。
