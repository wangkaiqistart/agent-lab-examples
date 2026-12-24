# 看到一次读取 SKILL.md，能证明方法被执行了吗？

为订单审查准备一份技能说明。用任务、路径、正文、动作与报告分别核对选择、加载、执行和交付。

## 复现

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python inspect_skill.py
python -m unittest discover -v
```

## 从代码里找证据

### 把描述和正文分开

[`inspect_skill.py · catalog`](inspect_skill.py)　读取受控样本的元数据，只把名称和用途送入目录，保留全文用于后续复核。

### 按同一任务串联事件

[`inspect_skill.py · evaluate`](inspect_skill.py)　要求有序的选择、成功加载、实际行动和完整报告。读取了相同文件名也必须核对目录与内容。

### 区分看起来相同的事件

[`test_trace.py · test_failed_or_wrong_read`](test_trace.py)　对照读取错误路径、工具失败和正文版本不符。三个反例都停在“已选择”。

## 如何核对结果

下面是标准输出。另用 [`test_trace.py`](test_trace.py) 核对 4 项测试，诊断日志和测试耗时无需逐字匹配。

```text
0 missing
1 selected
2 loaded
3 executed
4 reported
读取失败 selected
```

## 换一个条件

让加载事件失败却保留后续事件，再让另一任务补上动作。检查两次是否都不能把这项工作判成完成。

## 验证边界

说明和报告模板是真实文件，事件是合成记录。验证的是可观察的步骤覆盖，无法由此推导真实模型的选择率或报告质量。
