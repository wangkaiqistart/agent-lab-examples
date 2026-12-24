# 两个版本都过了三分之二，能直接换新版吗？

把实验、题目、源码和尝试编号绑定为配对键。比较六条结果，定位被平均分掩盖的退步、缺评和版本漂移。

## 复现

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python compare.py
python -m unittest discover -v
```

## 从代码里找证据

### 限定一条记录的身份

[`compare.py · index_runs`](compare.py)　索引同时带上实验、用例快照、输入版本和试次。重复键直接报错，避免覆盖之前的失败。

### 先对齐，再比较

[`compare.py · compare`](compare.py)　按事先冻结的计划逐题检查。缺记录或未知分数会保留在报告，任何核心题没有通过都暂停采用。

### 验证两边同时漏跑

[`test_pairs.py · test_missing_both`](test_pairs.py)　如果只比较两份报告的交集，两边都漏跑的题会凭空消失。检查计划能识别这个空洞。

## 如何核对结果

下面是标准输出。另用 [`test_pairs.py`](test_pairs.py) 核对 5 项测试，诊断日志和测试耗时无需逐字匹配。

```text
同分 (['improved', 'unchanged', 'regressed'], 'hold')
只有运行记录 (['unknown', 'unknown', 'unknown'], 'hold')
补齐 (['improved', 'unchanged', 'unchanged'], 'accept')
```

## 关键测试

**两版恰好都漏掉最后一题，配对比较能发现吗？**

从两份结果同时删掉末项，保留原评测计划。缺失题必须标为 unpaired，发布结论为 hold。只比较两边的交集会漏掉它。

[查看断言 · `Pairs.test_missing_both`](test_pairs.py#L23)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_pairs.Pairs.test_missing_both
```

## 换一个条件

交换候选结果的顺序，再改动一个源码版本。观察哪一次会真正破坏一一配对。

## 验证边界

使用人工评分和冻结的样本记录，判断只针对三个预先指定的核心题。未运行真实代码助手或评测服务。
