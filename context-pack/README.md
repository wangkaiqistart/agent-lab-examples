# 窗口缩小时，哪一条失败证据不能被裁掉？

把调用与结果作为一块材料，先为必须项留位，再按优先级选背景。观察预算恰好够用与少一个单位的差异。

## 复现

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python packing.py
python -m unittest discover -v
```

## 从代码里找证据

### 先留下反例

[`packing.py · compact_test_result`](packing.py)　只摘取未通过的断言，保留来源和版本。成功记录没有被误写为失败。

### 先配对再裁剪

[`packing.py · validate_pair`](packing.py)　一个块可以同时携带请求和结果。缺少结果、编号不匹配都不能组装为一次完成的调用。

### 按优先级选，按原序发

[`packing.py · pack`](packing.py)　强制项超限会阻止提交。可选项放不下时继续考察较小项，最后从原列表恢复顺序。

### 检查输出顺序

[`test_packing.py · test_original_order`](test_packing.py)　能装下高优先级历史时，验证它在时间线上仍然位于当前失败之前。

## 如何核对结果

下面是标准输出。另用 [`test_packing.py`](test_packing.py) 核对 5 项测试，诊断日志和测试耗时无需逐字匹配。

```text
可用 722，入选 194
request 保留原测试
assertion test-001 v1 1/3 项失败 [('equal', 100, False, True)]
REQUIRED_TOO_LARGE
```

## 关键测试

**输入预算为零时，能直接扔掉结果缺失的可选工具调用吗？**

分别删除结果和换成错误的配对标识。即使条目可丢弃、预算为零，也要先报告 MISSING_TOOL_RESULT，避免裁剪掩盖损坏的历史。

[查看断言 · `Packing.test_do_not_discard_broken_calls`](test_packing.py#L27)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_packing.Packing.test_do_not_discard_broken_calls
```

## 换一个条件

把预算从 722 改成 193，检查能否拒绝发送。再把结果编号改为另一笔调用，观察错误发生在选材前还是选材后。

## 验证边界

成本由测试样本给定。程序检查装配顺序与结构完整性，未接入分词器，不代表模型计费。
