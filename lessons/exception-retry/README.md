# 异常传播、清理与重试

Python 应用开发 · [阅读笔记](https://agent.wwkq.top/kb/primer/exception-retry/) · [对应源码研究](https://agent.wwkq.top/research/python-basics/)

先读 [实现提示词](prompt.txt)，再对照 [retry_model.py](retry_model.py)。

在本目录用 Python 3.12+ 运行 `python3 retry_model.py`。

预期最后一行输出

    primary → primary → backup｜参数错误只尝试一次

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在 `example/` 目录下新建并激活 Python 3.12 虚拟环境，运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

进入 `example/`，安装依赖后执行 `python3 test_retry.py`。等待函数只记录秒数。三种写法都遵守重试上限，认证失败只发一次。

- `example/retry.py`
- `example/jitter.py`
- `example/policy.py`
- `example/test_retry.py`
- `example/requirements.txt`
