# 用 FastAPI 搭建 CRUD 服务

Python 应用开发 · [阅读笔记](https://agent.wwkq.top/kb/primer/fastapi/) · [对应源码研究](https://agent.wwkq.top/research/mini-chat/)

先读 [实现提示词](prompt.txt)，再对照 [draft_store.py](draft_store.py)。

运行 `python3 draft_store.py`

预期最后一行输出

    创建 201｜重读 200｜冲突 409｜删除后 404

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在解压后的 `example/` 目录中操作。

建议新建 Python 3.12 虚拟环境，激活后运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

`python3 test_api.py` 运行内存版 CRUD 测试。再用 `python3 -m uvicorn main:app` 启动服务，在 `/docs` 对照路径和响应。

- `example/models.py`
- `example/db.py`
- `example/dependencies.py`
- `example/routers/agents.py`
- `example/routers/__init__.py`
- `example/main.py`
- `example/test_api.py`
- `example/requirements.txt`
