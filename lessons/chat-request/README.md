# 用 Python 完成一次对话请求

模型与 Agent 基础 · [阅读笔记](https://agent.wwkq.top/kb/primer/chat-request/) · [对应源码研究](https://agent.wwkq.top/research/chat-history/)

先读 [实现提示词](prompt.txt)，再对照 [chat_payload.py](chat_payload.py)。

在本目录用 Python 3.12+ 运行 `python3 chat_payload.py`。

预期最后一行输出

    第二次发送 4 条消息｜保留编号 W17｜省略历史需追问

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

解压本页的下载包，在 `example/` 用 `python3 -m pip install -r requirements.txt` 安装依赖。先用 `python3 test_client.py` 区分两种情况。缺少用量仍可显示完整回答，输出被截断时只能提示未完成。仅在显式设置 `USE_LIVE_MODEL=1`、`DEEPSEEK_API_KEY` 和 `LLM_MODEL` 后，`python3 llm_client.py` 才会发送两次在线请求。

- `example/llm_client.py`
- `example/requirements.txt`
- `example/test_client.py`
