# Agent Harness 如何验证一次代码修改

Agent 循环与编排 · [阅读笔记](https://agent.wwkq.top/kb/lesson/acceptance-gate/) · [对应源码研究](https://agent.wwkq.top/research/acceptance-gate/)

先读 [实现提示词](prompt.txt)，再对照 [verify.ts](verify.ts)。

运行 `node verify.ts`

预期最后一行输出

    过期、漂移、取消均拒绝，同版两项通过

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在解压后的 `example/` 目录中操作。

运行 `python3 test_turn.py`。该实现以字典表示事件和消息块，只验证本地消息配对和请求组装。没有发起商品调价、模型请求或远端缓存操作。

- `example/test_turn.py`
- `example/turn.py`
