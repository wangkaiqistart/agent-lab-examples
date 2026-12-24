# 可选的在线对照

先完成离线回放。确需调用自己选定的兼容服务时，另装 `python -m pip install -r online.txt`，在本机单独设置 `OPENAI_API_KEY`、`OPENAI_BASE_URL` 和 `OPENAI_MODEL`，运行 `python agent_loop_demo.py --online`。会发送测试问题和工具结果，可能计费。不要把密钥写进项目。

工具只接受两个审核过的固定算式。目录隔离不能提供系统级沙箱。宽松的 JSON 提取和按字符串包含判分是有意保留的反例，请先读测试再改动。
