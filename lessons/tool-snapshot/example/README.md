# 工单写入前的检查

在当前目录使用 Python 3.12。先在空目录创建虚拟环境，以下命令仅在本机运行。首次安装依赖需要访问软件源。

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python tool_runtime_demo.py
python -m unittest -v
```

调用方拿到一份工具定义后，注册表可能已经更新。先看 `Registry.snapshot` 保留了哪个版本，再看 `Runtime.invoke` 怎样根据调用编号关联结果。未获授权、参数不合法和工具停用时，检查写入函数的调用次数是否为零。即便注册时就有权限，执行时仍须检查工具是否停用。

把测试回执里的 `ticket_id` 改成空值，确认调用失败和工具已实际执行这两件事能同时成立。没有连接工单系统，不要靠重试来猜一笔写入是否成功。
