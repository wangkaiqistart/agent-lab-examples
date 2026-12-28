# 每步都没有超过上限，为什么总输出还是超了？

把请求限制、步骤用量和整轮消耗放进不同字段。对账时处理缺失值、明细冲突和下一轮的预算。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/output-budget/)

相关笔记　[单步输出上限与累计用量](https://agent.wwkq.top/kb/topics/output-budget/)

## 复现

只用加减法。先区分一次生成的上限和整个任务可用的总量。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python budget.py
python -m unittest discover -v
```

## 从代码里找证据

### 先检查回执自洽性

[`budget.py · summarize`](budget.py)　推理明细已经包含在总输出中。只有完整的步骤明细才能和整轮总数对账。

### 把观察变成下一步决策

[`budget.py · allow`](budget.py)　逐条扣减回执，兼容一次性迭代器。空列表表示尚未使用，单份回执如果缺少总用量就要暂停。下一步还要有明确且可执行的申请上限。

### 区分总量已知和每步已知

[`test_budget.py · test_unknown_steps`](test_budget.py)　能确认整轮总数超过一千，不代表能指认其中某一步违规。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 7 项，关键用例见 [`test_budget.py`](test_budget.py)。

```text
{'total': 1500, 'above_request_value': True, 'step_exceeded': False}
{'total': None, 'above_request_value': None, 'step_exceeded': None}
剩余 900，申请 900 或 901 True False
```

## 关键测试

**总量 1500、请求上限 1000，能判定哪一步超限吗？**

只提供汇总用量。总量高于请求值应为真，单步是否超限仍为未知。没有分步回执时，强行填真或假都会丢失信息。

[查看断言 · `Budget.test_unknown_steps`](test_budget.py#L15)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_budget.Budget.test_unknown_steps
```

## 换一个条件

给出总量但删除步骤明细，观察哪些结论还成立。再删除总量，检查是否仍然会默认放行下一步。

## 验证边界

用量与推理明细都是人工样本，单步和整轮是两种假设契约。未访问任何供应商接口，不能据此推断线上参数语义。
