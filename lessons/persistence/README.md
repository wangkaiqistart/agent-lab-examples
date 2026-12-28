# 用数据库保存事实，用缓存加速读取

HTTP 与数据服务 · [阅读笔记](https://agent.wwkq.top/kb/primer/persistence/) · [对应源码研究](https://agent.wwkq.top/research/draft-store/)

先读 [实现提示词](prompt.txt)，再对照 [conversation_cache.py](conversation_cache.py)。

运行 `python3 conversation_cache.py`

预期最后一行输出

    重复写入已回滚｜更新后读到第二版｜删除后无缓存

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在解压后的 `example/` 目录中操作。

建议新建 Python 3.12 虚拟环境，激活后运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

运行 `python3 test_api.py`，在临时数据库中验证新增、唯一性冲突、修改、读回和删除。`python3 -m uvicorn main:app` 会在当前目录创建 `agent.db`。

- `example/database.py`
- `example/models.py`
- `example/schemas.py`
- `example/main.py`
- `example/requirements.txt`
- `example/test_api.py`
