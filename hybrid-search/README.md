# 给混合检索加上类型限制，为什么第一名还是文档？

对照先取前几名与先筛选两种顺序。用代码、规则、旧记忆和另一项目的片段演练两条召回路径。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/hybrid-search/)

相关笔记　[给 Codebase Agent 接入记忆与检索](https://agent.wwkq.top/kb/lesson/hybrid-search/)

## 复现

先了解按相似度取前几名的过程。对比两种顺序时要保持候选数据不变。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python search.py
python -m unittest discover -v
```

## 从代码里找证据

### 定义一个共同范围

[`search.py · eligible`](search.py)　逐一核对项目、版本与类型。未提供明确项目或版本时拒绝请求。

### 两条分支独立过滤

[`search.py · hybrid_retrieve`](search.py)　先删掉不适用候选，再让每条分支贡献至多 k 个名次。融合后的来源再查一次。

### 保留失败时的证据

[`search.py · answer`](search.py)　查不到材料与已有材料却生成超时是两种结果，后者保留可人工检查的来源。

### 验证顺序差异

[`test_search.py · test_cut_too_early`](test_search.py)　关键词榜是 A、B、C，只有 C 合格。先过滤再取一条能命中 C。对照 test_an_already_cut_list_cannot_recover_c，观察上游只交回 A 时还有什么结果。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 11 项，关键用例见 [`test_search.py`](test_search.py)。

```text
code ('retrieved', ['C'], None)
missing ('no_evidence', [], None)
None ('retrieved', ['C', 'B', 'A'], None)
```

## 关键测试

**先取第一名再检查访问范围，会漏掉什么？**

固定榜单 A、B、C，仅 C 合格。先截取一条再过滤会返回空集合，先确定范围再取一条应命中 C。

[查看断言 · `Scope.test_cut_too_early`](test_search.py#L15)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_search.Scope.test_cut_too_early
```

## 换一个条件

将向量候选移空，让关键词榜的第一名为文档。查一条代码，比较提前裁剪、漏筛一侧和双侧筛选。

## 验证边界

这里有两份完整的人工榜单，先限定范围再截取。若上游服务已截到只剩 A，即使再筛一遍也找不回 C。真实检索要把授权和范围条件送到数据源。

## 同一目录里的扩展练习

- [`python notebook.py`](notebook.py)　读回跨会话保存的来源线索。文档写 30 分钟、代码写 20 分钟，两份依据都应留下。
