# 什么时候该继续查，什么时候应该把问题交回用户？

把补问、检索、重试和交付拆成小函数。让两个不同入口复用同一组判定，比较候选排名与可交付结论。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/agent-decisions/)

相关笔记　[智能体发展简史](https://agent.wwkq.top/kb/primer/rule-agent/) · [LLM、上下文与工具如何配合](https://agent.wwkq.top/kb/primer/tool-context/) · [按任务选择五种 Agent 设计模式](https://agent.wwkq.top/kb/primer/design-patterns/) · [从 Prompt 到 Graph 定位故障](https://agent.wwkq.top/kb/primer/graph-debug/) · [RAG 的分块、向量化、检索与生成](https://agent.wwkq.top/kb/primer/rag-basics/) · [让 Agent 根据证据调整检索](https://agent.wwkq.top/kb/primer/adaptive-retrieval/) · [ReAct 与 Plan-and-Execute](https://agent.wwkq.top/kb/lesson/react-plan/)

## 复现

能读条件分支即可。先写下当前缺少的信息，再判断谁能补齐。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python decisions.py
python -m unittest discover -v
```

## 从代码里找证据

### 缺少事实时先补问

[`shipping.py · next_step`](shipping.py)　先补收货地，再核对仓库和库存。一件也没有就另找仓库，只有库存充足且线路确认可达才答应次日送达。

### 分数决定阅读次序

[`tickets.py · rank`](tickets.py)　两个二维向量来自人工设定，点积最高的材料仍需核对实际票种。

### 限制可走的下一条路

[`choose.py · choose`](choose.py)　先看票种和证据，再看是否还有重写预算和可用来源。冲突不靠反复搜索自动消失。

### 分别处理超时和缺失

[`delivery.py · decide`](delivery.py)　仅当未核验项都明确超时且还有预算才重试，其他情况保留草稿。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 10 项，关键用例见 [`test_decisions.py`](test_decisions.py)。

```text
配送 ask_region
候选 ['r1', 'r2'] 证据冲突 conflict
验收 ('retry', ['C']) ('draft', ['C'])
```

## 关键测试

**只差一项检查时，超时能否算作已经完成？**

A、B 已核实，缺 C 时只生成草稿。C 超时且仍有预算时只重试 C，补齐 C 的核实记录后才允许发布。

[查看断言 · `DecisionTests.test_timeout`](test_decisions.py#L38)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_decisions.DecisionTests.test_timeout
```

## 换一个条件

把一项超时改成完全没有记录，再把剩余预算提高到两次。确认有预算也不能据此断言可以安全重试。

## 验证边界

物流、票种与审核任务是独立的教学输入。只运行确定性规则，未连接外部低代码平台或让模型自主操作。

## 同一目录里的扩展练习

- [`python tasks.py`](tasks.py)　把同一套判断用于改签、查件和发布。三次查询仍没进展时转人工。
