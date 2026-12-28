# 用 FastAPI 搭建 CRUD 服务

Python 应用开发 · [阅读笔记](https://agent.wwkq.top/kb/primer/fastapi/) · [对应源码研究](https://agent.wwkq.top/research/mini-chat/)

先读 [实现提示词](prompt.txt)，再对照 [draft_store.py](draft_store.py)。

在本目录用 Python 3.12+ 运行 `python3 draft_store.py`。

预期最后一行输出

    创建 201｜重读 200｜冲突 409｜删除后 404

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在 `example/` 目录下新建并激活 Python 3.12 虚拟环境，运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

在 `example/` 执行 `python3 test_api.py`。创建返回 201，读回的名称已去空白，错误修改前后记录完全一致。只改描述时原工具保留，传入 `[]` 后列表清空，温度能更新为 0。删除返回 200 和确认内容，再读返回 404。开启鉴权后，没有凭据和凭据不符都会返回 401。

- `example/models.py`
- `example/db.py`
- `example/dependencies.py`
- `example/routers/agents.py`
- `example/routers/__init__.py`
- `example/main.py`
- `example/test_api.py`
- `example/requirements.txt`
