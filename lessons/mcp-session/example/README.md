# 用两个本地进程核对一次查单

在当前目录使用 Python 3.12。先在空目录创建虚拟环境，以下命令仅在本机运行。首次安装依赖需要访问软件源。

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
USE_LIVE_MODEL=0 python host.py
python -m unittest -v
```

`host.py` 使用 MCP 2.0.0 的客户端启动 `server.py`，通过标准输入输出调用工具。先查 `ord_1001`，再漏传编号，最后查不存在的订单。三次提议只有两次送到服务，返回依次为 `shipped`、`INVALID_ARGUMENT` 和 `ORDER_NOT_FOUND`。最后的 `LIVE SKIP` 表示没请求在线模型。

在 `test_host.py` 里把正常结束换成输出截断，即使参数完整，也不应调用工具。再试着同时给出旧字段 `function_call` 和 `tool_calls`，或让同一个参数出现两次。请求有歧义时，发送次数都应是零。测试用预设的模型回执检查这个分支。若连进程都没启动，先确认当前目录与解释器，再检查 MCP 的安装版本。
