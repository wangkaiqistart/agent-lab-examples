# 把任务规则写进 Prompt

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/prompt-rules/) · [对应源码研究](https://agent.wwkq.top/research/chat-history/)

先读 [实现提示词](prompt.txt)，再对照 [prompt_rules.py](prompt_rules.py)。

在本目录用 Python 3.12+ 运行 `python3 prompt_rules.py`。

预期最后一行输出

    消息 4 条｜学生输入隔离｜拒绝 4 个不合规答复

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在 `example/` 目录下新建并激活 Python 3.12 虚拟环境，运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

`python3 review_code.py` 只显示系统提示词，`python3 test_review.py` 用固定回包验证请求和异常。只有设置 `DEEPSEEK_API_KEY` 和 `DEEPSEEK_MODEL` 后手动运行 `python3 review_code.py --online` 才会访问外部服务并可能产生费用。

- `example/review_code.py`
- `example/test_review.py`
- `example/requirements.txt`
