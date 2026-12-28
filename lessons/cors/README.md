# 凭据、资源权限与浏览器跨域

HTTP 与数据服务 · [阅读笔记](https://agent.wwkq.top/kb/primer/cors/) · [对应源码研究](https://agent.wwkq.top/research/mini-chat/)

先读 [实现提示词](prompt.txt)，再对照 [access_policy.py](access_policy.py)。

运行 `python3 access_policy.py`

预期最后一行输出

    正常 200｜过期 401｜跨用户 403｜未授权来源无跨域头

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在解压后的 `example/` 目录中操作。

建议新建 Python 3.12 虚拟环境，激活后运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

`python3 test_api.py` 在进程内使用随机测试签名密钥，不读取已有密钥。单独启动 `main.py` 时，需为服务单独配置 `JWT_SIGNING_KEY`。测试用例在本地注入已认证身份，用 MockTransport 模拟模型超时。默认 `/login` 未接入身份服务，返回 401。

- `example/tokens.py`
- `example/main.py`
- `example/test_api.py`
- `example/chat_client.py`
- `example/requirements.txt`
