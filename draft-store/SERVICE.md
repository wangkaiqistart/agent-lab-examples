# 草稿存储实验

两个窗口都读到 v1，先保存的人把正文改成了「周六」。后到的保存请求能覆盖这次修改吗？

这是单人本机练习。只输入虚构文字。示例没有账号、权限校验、生产迁移和备份机制。它与 Mini Chat 分别运行，使用自己的草稿结构和端口。

## 先用文件验证重启

在解压后的 `draft-store` 目录执行。以下以 macOS 或 Linux 与 Python 3.12 为例。

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest -q
python check_restart.py
```

检查程序依次启动、关闭两个本机 Uvicorn 进程。它们共用同一份临时 SQLite 文件。第一个进程把 v1 改成 v2，第二个进程收到带 v1 的更新时返回 409，读回「周六」和 v2。临时文件在结束时清理。

要手动试验，运行 `python -m uvicorn storage:local --factory --host 127.0.0.1 --port 8766`。另开终端执行以下命令。新建记录会写入当前工作目录的 `drafts.sqlite3`，重启时保持相同目录。用 Ctrl+C 停止服务。

```sh
base=http://127.0.0.1:8766
id=$(curl -fsS "$base/drafts" -H 'Content-Type: application/json' -d '{"body":"周五"}' | python3 -c 'import json,sys; print(json.load(sys.stdin)["id"])')
curl -i "$base/drafts/$id"
curl -i "$base/drafts/$id"
curl -i -X PUT "$base/drafts/$id" -H 'Content-Type: application/json' -d '{"body":"周六","revision":1}'
curl -i -X PUT "$base/drafts/$id" -H 'Content-Type: application/json' -d '{"body":"周日","revision":1}'
curl -i "$base/drafts/$id"
```

两次修改的预期状态依次为 200 和 409。版本比较和更新发生在同一条 SQL 中。冲突后先读回最新内容，再由编辑者决定如何合并。

## 再加 PostgreSQL 和 Redis

先停本机 8766 上的实验服务。以下可选练习需要 Docker Compose、镜像源和 Python 3。`stack.sh` 首次生成仅供本机实验的随机数据库口令，保存在 `.local-pass`。只在此目录使用它，保留数据卷时也要保留这份口令。勿分享口令、完整环境或展开的 Compose 配置。

```sh
sh stack.sh config --quiet
sh stack.sh up --build --wait
sh stack.sh ps
```

重复上面的请求，从创建新草稿开始。数据库和缓存只在项目的数据网络内访问，只有 API 发布本机端口。两次连续读取应依次看到 `X-Source: database`、`X-Source: cache`。缓存保留 60 秒。每次仍先查询数据库版本，所以命中只省去正文读取。提交成功后再删除旧键，即使迟到的请求把旧键填回去，新读者也查新版键。

```sh
sh stack.sh stop cache
curl -i "$base/drafts/$id"
curl -i "$base/health/ready"
sh stack.sh start cache
sh stack.sh down
```

缓存不可用时预期回源，数据库可用时就绪检查仍成功。`down` 保留数据库卷。下次用相同目录和口令启动，仍可用旧 ID 读取。配置解析、真实 PostgreSQL 与 Redis 的本机进程测试、容器网络验证是三件不同的事。请分别核对配置、服务日志与下列请求结果，再记录实际覆盖范围。

### 复核容器中的读写

另有 [PostgreSQL 17 配置](compose.pg17.yaml)。本地复核使用独立项目名与空数据卷，数据库是 PostgreSQL 17.12，缓存是 Redis 7.4.12。此组合与默认的 PostgreSQL 16 配置分开记录。切换数据库大版本前，请先为实验准备不同的卷，不能用旧数据目录直接启动另一个大版本。

```sh
sh stack.sh -p draftpg17 -f compose.yaml -f compose.pg17.yaml up --build --wait
python check_stack.py
sh stack.sh -p draftpg17 -f compose.yaml -f compose.pg17.yaml down
```

核对新建记录两次读取分别来自数据库和缓存。两次编辑都以原版本为前提，预期分别返回 200 和 409。停掉缓存再读时数据库仍应返回新版，重启 API 后再读两次，第二次应能命中缓存。此处保留数据卷，重复运行会增加一条虚构的本机草稿。
