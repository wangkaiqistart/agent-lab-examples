# Prompt 提示词设计

模型调用与网关 · [阅读笔记](https://agent.wwkq.top/kb/lesson/prompt-contract/) · [对应源码研究](https://agent.wwkq.top/research/prompt-contract/)

先读 [实现提示词](prompt.txt)，再对照 [template_regression.py](template_regression.py)。

在本目录用 Python 3.12+ 运行 `python3 template_regression.py`。

预期最后一行输出

    v2 通过 4 个场景，均未授权创建工单

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在 `example/` 运行 `python3 prompt_template_demo.py`，验证四组渲染输入和模拟创建处理器的调用次数。文末 `template_regression.py` 只看普通投诉有没有单号，假设非空单号已经由宿主核对。它检查消息与允许动作，不查询订单，也没有创建处理器。

- `example/prompt_template_demo.py`
