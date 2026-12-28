# 决策没通过校验，工具会执行吗？

一次决策允许首次生成和两次纠正。如果连续三次缺少 query，程序何时可以返回缓存？检查两组生成次数与实际搜索次数。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/structured-repair/)

相关笔记　[结构化输出与自动修复](https://agent.wwkq.top/kb/lesson/structured-repair/)

## 复现

建议先熟悉 JSON 对象与 Pydantic 字段校验。留意哪些限制需要同时检查两个字段。

进入本目录，使用 Python 3.12 的独立环境。先安装当前示例的依赖。

```sh
python -m pip install -r requirements.txt
python decision.py
python -m unittest discover -v
```

## 从代码里找证据

### 把缺字段和空值分开

[`decision.py · AgentDecision`](decision.py)　搜索与结束共享三字段协议。空值可以明确表达不适用，但不能省略键，两个动作还要分别校验字段组合。

### 提取可修复的错误

[`decision.py · validate_decision`](decision.py)　校验器只返回字段路径和错误类别。修复函数另附上一次原始回复，让替身区分错误内容和已有观察。

### 先让候选合格

[`decision.py · decide_with_repair`](decision.py)　首次请求加两次纠正是在同一决策内。校验函数和模型替身都拿不到搜索工具。

### 只接受仍有依据的缓存

[`decision.py · run`](decision.py)　首次检索后上下文已经改变。后续即使完全相同的任务命中了新鲜缓存，也必须放弃旧回答。

### 检查真正的副作用

[`test_decision.py · test_never_search_on_failure`](test_decision.py)　有缓存与无缓存的返回状态不同，但两条路径中搜索函数都必须是零次调用。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 9 项，关键用例见 [`test_decision.py`](test_decision.py)。

```text
failed 生成 3 搜索 0
degraded 生成 3 搜索 0
```

## 关键测试

**修复次数耗尽时，有缓存就能继续执行搜索吗？**

让模型连续交回无效决策。无缓存时失败，有缓存时降级，两组都调用模型三次，搜索零次。检查副作用才能分辨降级与误执行。

[查看断言 · `Rules.test_never_search_on_failure`](test_decision.py#L37)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_decision.Rules.test_never_search_on_failure
```

## 换一个条件

先删掉 query，再把它写成 null，比较缺键与字段组合错误。让三次决策输出都不合格，分别给出 300 秒和 301 秒前的同任务 v1 缓存。前者可降级，后者失败，两组都不应搜索。

## 验证边界

替身返回原始 JSON，缓存是带时区的内存样本。没有请求模型或真实搜索服务，缓存只允许用于首个决策失败的任务。
