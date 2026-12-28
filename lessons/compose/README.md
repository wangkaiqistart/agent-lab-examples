# 用 Compose 编排服务与依赖

容器与服务运维 · [阅读笔记](https://agent.wwkq.top/kb/primer/compose/) · [对应源码研究](https://agent.wwkq.top/research/mini-chat/)

先读 [实现提示词](prompt.txt)，再对照 [compose_ready.py](compose_ready.py)。

运行 `python3 compose_ready.py`

预期最后一行输出

    数据库就绪可开管理页｜缓存也就绪才可开 API

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在解压后的 `example/` 目录中操作。

建议新建 Python 3.12 虚拟环境，激活后运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

先安装 `requirements.txt`，再运行 `python3 -m pip install -r requirements-test.txt` 和 `python3 test_stack.py`。这条路径只用 SQLite 和内存缓存替身。若要启动容器，在新目录将 `.env.example` 复制成 `.env`，配置测试用的 `POSTGRES_PASSWORD` 和 `DATABASE_URL`，先执行 `docker compose config -q`。

- `example/app/database.py`
- `example/app/__init__.py`
- `example/app/models.py`
- `example/app/schemas.py`
- `example/app/main.py`
- `example/Dockerfile`
- `example/.dockerignore`
- `example/requirements.txt`
- `example/.env.example`
- `example/compose.yaml`
- `example/requirements-test.txt`
- `example/test_stack.py`
