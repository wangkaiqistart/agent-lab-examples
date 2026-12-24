# 给混合检索加上类型限制，为什么第一名还是文档？

对照先取前几名与先筛选两种顺序。用代码、规则、旧记忆和另一项目的片段演练两条召回路径。

## 复现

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

[`test_search.py · test_cut_too_early`](test_search.py)　同一份榜单中先取一条再筛选会丢失有效代码。用正确顺序可以找回。

## 如何核对结果

下面是标准输出。另用 [`test_search.py`](test_search.py) 核对 4 项测试，诊断日志和测试耗时无需逐字匹配。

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

两份排名均由人工提供，模拟召回器返回的全集。示例关注过滤与融合的位置，实际检索还需在数据源层执行授权。
