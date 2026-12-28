# LLM Wiki 与知识资产治理

上下文、记忆与检索 · [阅读笔记](https://agent.wwkq.top/kb/lesson/wiki-impact/) · [对应源码研究](https://agent.wwkq.top/research/wiki-impact/)

先读 [实现提示词](prompt.txt)，再对照 [wiki.py](wiki.py)。

在本目录用 Python 3.12+ 运行 `python3 wiki.py`。

预期最后一行输出

    需复核 会话说明、验收页，仅共享读者可见

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

[配套工程的启动方式与测试说明](example/README.md)

## 配套工程

在 `example/` 目录中操作。

- `example/README.md`
- `example/corpus/docs/session-rules.md`
- `example/corpus/docs/testing.md`
- `example/corpus/docs/logout.md`
- `example/corpus/docs/others.html`
- `example/corpus/docs/incidents.csv`
- `example/corpus/app/session.py`
- `example/corpus/app/auth.py`
- `example/corpus/config.py`
- `example/corpus/tests/test_session.py`
- `example/update/session-rules.md`
- `example/update/proposal.md`
- `example/review.py`
- `example/test_review.py`
