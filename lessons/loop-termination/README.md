# 循环终止与死循环识别

Agent 循环与编排 · [阅读笔记](https://agent.wwkq.top/kb/lesson/loop-termination/) · [对应源码研究](https://agent.wwkq.top/research/loop-stop/)

先读 [实现提示词](prompt.txt)，再对照 [guard.ts](guard.ts)。

在本目录用 Node.js 24 运行 `node guard.ts`。

预期最后一行输出

    请求 4 次，执行 3 次，最后一次被拦截
