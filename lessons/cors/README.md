# 凭据、资源权限与浏览器跨域

HTTP 与数据服务 · [阅读笔记](https://agent.wwkq.top/kb/primer/cors/) · [对应源码研究](https://agent.wwkq.top/research/mini-chat/)

先读 [实现提示词](prompt.txt)，再对照 [access_policy.py](access_policy.py)。

在本目录用 Python 3.12+ 运行 `python3 access_policy.py`。

预期最后一行输出

    正常 200｜过期 401｜跨用户 403｜未授权来源无跨域头

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

解压后进入 `example/`，在独立环境执行 `python3 -m pip install -r requirements.txt`。`python3 test_api.py` 在进程内使用随机测试签名密钥，不读取已有密钥。用 `python3 -m uvicorn main:app` 单独启动服务时，需为服务单独配置 `JWT_SIGNING_KEY`。测试用例在本地注入已认证身份，用 MockTransport 模拟模型超时。默认 `/login` 未接入身份服务，返回 401。

- `example/tokens.py`
- `example/main.py`
- `example/chat_client.py`
- `example/test_api.py`
- `example/requirements.txt`
