# Python 工程工具链

Python 应用开发 · [阅读笔记](https://agent.wwkq.top/kb/primer/dependencies/) · [对应源码研究](https://agent.wwkq.top/research/mini-chat/)

先读 [实现提示词](prompt.txt)，再对照 [check_project.py](check_project.py)。

在本目录用 Python 3.12+ 运行 `python3 check_project.py`。

预期最后一行输出

    正确版本通过｜错误版本被 test_total 拦截

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在 `example/` 目录中操作。

在 macOS 或 Linux 安装 Python 3.12、Bash 和 Git。执行 `bash init_project.sh reader_api`，进入 `reader_api/`，按生成的 README 安装开发依赖并运行测试。预期收集 6 项。回到上级目录再运行同一命令，脚本应以非零状态退出，原文件保持不变。

- `example/init_project.sh`
