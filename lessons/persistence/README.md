# 用数据库保存事实，用缓存加速读取

HTTP 与数据服务 · [阅读笔记](https://agent.wwkq.top/kb/primer/persistence/) · [对应源码研究](https://agent.wwkq.top/research/draft-store/)

先读 [实现提示词](prompt.txt)，再对照 [conversation_cache.py](conversation_cache.py)。

在本目录用 Python 3.12+ 运行 `python3 conversation_cache.py`。

预期最后一行输出

    重复写入已回滚｜更新后读到第二版｜删除后无缓存

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在 `example/` 目录下新建并激活 Python 3.12 虚拟环境，运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

在 `example/` 的独立环境安装依赖。`python3 tools_sql.py` 演示临时表查询，`python3 test_api.py` 检查写入、更新、读回和删除，无需启动 Redis。

- `example/tools_sql.py`
- `example/database.py`
- `example/models.py`
- `example/schemas.py`
- `example/main.py`
- `example/test_api.py`
- `example/redis_demo.py`
- `example/requirements.txt`
