# 对照普通响应和逐段到达的事件

在当前目录使用 Python 3.12。先在空目录创建虚拟环境，以下命令仅在本机运行。首次安装依赖需要访问软件源。

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
CHAT_DEMO=true python -m pytest -q
CHAT_DEMO=true python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

启动后打开 [本机演示页](http://127.0.0.1:8000/demo)，用同一句话各请求一次。检查逐段拼起来的内容、完成事件和请求标识。按 Ctrl+C 退出。端口被占用时可更换端口，浏览器也要用同一个端口。

`app/routers/` 定义 HTTP 行为，`app/services/` 解释模型回复。`tests/test_sdk_stream.py` 从本地传输层注入数据，让 SDK 解析事件。试着在输出半句后截断，观察程序会不会错误报告完成。默认演示不需要密钥，不验证线上模型或公网延迟。
