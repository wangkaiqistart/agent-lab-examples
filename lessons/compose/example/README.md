# 写入成功后断线，重试会多建一条吗？

先从 [Compose 笔记](https://agent.wwkq.top/kb/primer/compose/) 下载完整练习，在解压后的 `example/` 操作。这里的接口会写入和删除练习数据，只用本机新建的测试栈。

## 先跑离线测试

使用 Python 3.12。第一次安装依赖需要访问软件源。

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt -r requirements-test.txt
python test_stack.py
```

测试用 SQLite 和内存 Redis 替身。第一次创建得到 201，模拟丢失回执后用原请求号重试，得到 200 和同一个编号。再看 `app/main.py` 怎样处理缓存读写失败。缓存里即使残留旧值，已删除的记录也不能再出现。

## 换成本机三个容器

需要 Docker 和支持 `up --wait` 的 Compose。首次启动会下载镜像并构建应用。选一个没用过的项目名和空闲端口，开一个没有预设数据库或缓存地址的终端。

```sh
export API_PORT=8768 COMPOSE_PROJECT_NAME=lab_agents_8768
python3 init_env.py
docker compose config --quiet
docker compose up -d --build --wait
python3 check_http.py "$API_PORT"
docker compose down
```

`init_env.py` 只在首次启动时运行。它生成本机 `.env`，已有文件会保留。再次启动同一个项目时跳过这一行，保留原配置和数据库卷。端口冲突时更换 `API_PORT`，检查脚本也要使用同一个端口。

`check_http.py` 创建一条随机命名的记录。保留请求号但改名会收到 409，删除该记录后再发旧请求会收到 410。脚本执行中断时先查看 `docker compose ps` 和错误位置，确认仍在自己的练习目录后用 `docker compose down` 停机。该命令保留数据卷。
