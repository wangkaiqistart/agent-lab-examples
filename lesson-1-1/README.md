# 1-1 第一个 Agent 循环

这个目录演示一次最小的工具调用循环：模型提出 `get_weather` 或 `run_python`，程序执行工具，把结果写回消息历史，再请求下一轮回答。

## 在 Codespaces 中运行

无需 API 密钥，直接运行离线回放：

```bash
cd lesson-1-1
python3 replay_loop.py
```

脚本使用固定回复替代模型，验证天气查询、计算、结果回填、缺少参数、未知工具和运行时错误。成功时退出码为 `0`，JSON 结果中的 `ok` 为 `true`。

## 在线运行

在线运行需要在 Codespaces 的 Secrets 中配置 `OPENAI_API_KEY`。源码默认读取环境变量，不把密钥写入文件。
