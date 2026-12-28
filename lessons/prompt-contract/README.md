# Prompt 提示词设计

模型调用与网关 · [阅读笔记](https://agent.wwkq.top/kb/lesson/prompt-contract/) · [对应源码研究](https://agent.wwkq.top/research/prompt-contract/)

先读 [实现提示词](prompt.txt)，再对照 [template_regression.py](template_regression.py)。

运行 `python3 template_regression.py`

预期最后一行输出

    v2 通过 4 个场景，均未授权创建工单

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在解压后的 `example/` 目录中操作。

`example/prompt_template_demo.py` 检查模板和授权。文末的 `template_regression.py` 只比较四个输入对应的消息与允许动作。

- `example/prompt_template_demo.py`
