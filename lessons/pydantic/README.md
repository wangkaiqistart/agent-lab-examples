# Pydantic 数据建模

Python 应用开发 · [阅读笔记](https://agent.wwkq.top/kb/primer/pydantic/) · [对应源码研究](https://agent.wwkq.top/research/python-basics/)

先读 [实现提示词](prompt.txt)，再对照 [model_contract.py](model_contract.py)。

运行 `python3 model_contract.py`

预期最后一行输出

    合法请求 1｜拒绝 4｜错误路径 limits.max_tokens

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在解压后的 `example/` 目录中操作。

建议新建 Python 3.12 虚拟环境，激活后运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

先用 `python3 demo_session.py` 查看一次会话，再用 `python3 test_models.py` 检查 JSON 往返、凭据排除、调用编号、步骤引用和输入约束。

- `example/sessions.py`
- `example/demo_session.py`
- `example/tool_models.py`
- `example/agent_api.py`
- `example/requirements.txt`
- `example/test_models.py`
