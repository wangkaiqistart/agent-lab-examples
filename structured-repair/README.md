# 决策没通过校验，工具会执行吗？

给模型三次返回机会，记录每次的错误路径。检查搜索只发生在完整校验之后，以及哪种缓存还能用。

## 复现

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

[`decision.py · validate_decision`](decision.py)　只保留字段路径和分类，不回显整个原始输入。协议错误进入修复流程，其他异常直接上抛。

### 先让候选合格

[`decision.py · decide_with_repair`](decision.py)　首次请求加两次纠正是在同一决策内。校验函数和模型替身都拿不到搜索工具。

### 只接受仍有依据的缓存

[`decision.py · run`](decision.py)　首次检索后上下文已经改变。后续即使完全相同的任务命中了新鲜缓存，也必须放弃旧回答。

### 检查真正的副作用

[`test_decision.py · test_never_search_on_failure`](test_decision.py)　有缓存与无缓存的返回状态不同，但两条路径中搜索函数都必须是零次调用。

## 如何核对结果

下面是标准输出。另用 [`test_decision.py`](test_decision.py) 核对 8 项测试，诊断日志和测试耗时无需逐字匹配。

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

先删掉 query，再把 query 显式写成 null。检查两次的错误码，观察最后一轮仍不合格时工具执行次数。

## 验证边界

替身返回原始 JSON，缓存是带时区的内存样本。没有请求模型或真实搜索服务，缓存只允许用于首个决策失败的任务。
