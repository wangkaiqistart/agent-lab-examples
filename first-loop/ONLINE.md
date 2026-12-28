# 可选的在线对照

先完成离线回放。确需调用自己选定的兼容服务时，另装 `python -m pip install -r online.txt`，在本机单独设置 `OPENAI_API_KEY`、`OPENAI_BASE_URL` 和 `OPENAI_MODEL`，运行 `python agent_loop_demo.py --online`。会发送测试问题和工具结果，可能计费。不要把密钥写进项目。

工具只接受两个审核过的固定算式。目录隔离不能提供系统级沙箱。默认解析器拒绝缺少参数的工具请求。回放单独开启 `strict=False` 展示宽松解析会把坏请求当成普通回答。按字符串包含判分也只用于展示它的局限。
