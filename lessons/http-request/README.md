# 从 HTTP 报文读懂一次请求

HTTP 与数据服务 · [阅读笔记](https://agent.wwkq.top/kb/primer/http-request/) · [对应源码研究](https://agent.wwkq.top/research/mini-chat/)

先读 [实现提示词](prompt.txt)，再对照 [http_contract.py](http_contract.py)。

运行 `python3 http_contract.py`

预期最后一行输出

    限流后成功｜401 不重试｜异常正文被拒绝

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在解压后的 `example/` 目录中操作。

建议新建 Python 3.12 虚拟环境，激活后运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

执行 `python3 retry_chat.py` 验证重试，再执行 `python3 test_api.py` 验证工具注册服务。也可运行 `python3 -m uvicorn tool_api:app`，打开 `/docs` 依次创建、查询和删除工具。

- `example/tool_api.py`
- `example/retry_chat.py`
- `example/requirements.txt`
- `example/test_api.py`
