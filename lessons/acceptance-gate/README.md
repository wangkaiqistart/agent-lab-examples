# Agent Harness 如何验证一次代码修改

Agent 循环与编排 · [阅读笔记](https://agent.wwkq.top/kb/lesson/acceptance-gate/) · [对应源码研究](https://agent.wwkq.top/research/acceptance-gate/)

先读 [实现提示词](prompt.txt)，再对照 [verify.ts](verify.ts)。

在本目录用 Node.js 24 运行 `node verify.ts`。

预期最后一行输出

    过期、漂移、取消均拒绝，同版两项通过

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

进入本页下载包的 `example/`，运行 `python3 test_turn.py`。A 的本地结果已回填，B 标记为待核，第二次补齐为 0。这里没有真的调价、请求模型或访问远端缓存。回填 B 的错误标记只为闭合消息，业务结果仍需对账。

在 `example/` 执行 `python3 -m unittest -v test_change`。三项测试分别检查前置条件、重复请求和异常后的批准标记。

- `example/test_turn.py`
- `example/change.py`
- `example/test_change.py`
- `example/turn.py`
