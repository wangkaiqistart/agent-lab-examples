# 测试进程已经失败，为什么流水线还显示成功？

让上游打印一行后以状态七退出。比较管道默认结果与 pipefail，再在带空格的工作目录里检查失败日志。

## 复现

进入本目录，使用 Python 3.12 的独立环境。先安装当前示例的依赖。

```sh
python -m pip install -r requirements.txt
python pipeline.py
python -m unittest discover -v
```

## 从代码里找证据

### 查看管道末端

[`pipeline.py · pipe_demo`](pipeline.py)　统计行数的命令能正常结束。开启 pipefail 才可以从管道状态察觉前一段的失败。

### 在独立目录里检验脚本

[`pipeline.py · run_check`](pipeline.py)　为子进程显式设置 Python 环境并传递完整路径，参数列表避免带空格的路径被拆开。

### 检查失败时留下的证据

[`test_pipeline.py · test_failed`](test_pipeline.py)　断言有失败日志、没有成功提示、进程返回非零。只检查其中一项不足以证明脚本正确。

## 如何核对结果

下面是标准输出。另用 [`test_pipeline.py`](test_pipeline.py) 核对 3 项测试，诊断日志和测试耗时无需逐字匹配。

```text
行数、状态、行数、状态 ['1', '0', '1', '7']
失败样本退出码 1 成功提示 False
```

## 关键测试

**日志成功写入后，失败的检查会被误报为通过吗？**

在带空格的临时路径运行失败样本。检查退出码为 1，日志中有 failed，标准输出没有“检查通过”。三个条件分别覆盖状态、留证与提示。

[查看断言 · `Pipe.test_failed`](test_pipeline.py#L19)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_pipeline.Pipe.test_failed
```

## 换一个条件

保留日志管道，先移除再恢复 pipefail。让测试失败一次，观察最终退出码和“检查通过”是否仍然同时出现。

## 验证边界

需要 Bash 和 pytest。只运行仓库内固定脚本和临时目录里生成的自测输入，不访问系统服务或真实项目的测试环境。
