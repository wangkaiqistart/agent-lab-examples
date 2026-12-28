# 库存预占了几次？

在这个 `example/` 目录中用 Python 3.12+ 运行。只依赖标准库和本机 SQLite，不读取生产数据或模型配置。

```sh
python3 -m unittest -v
python3 compare.py
```

每次生成一个新的 `reports-*/` 目录。先打开 `duplicate-v1.json` 和 `duplicate-v2.json`。两版都返回两次成功，v1 的库存从 10 降到 6，v2 只降到 8。看 `after.records` 就能确认写了几次。

1. `inventory.py` 提供两种实现。v1 跳过去重，v2 在 SQLite 写事务中按请求编号查询并核验参数。
2. `trials.py` 定义六个场景。每次新建临时文件，从库存 10 开始，记录输入、响应、实际写入和版本。并发场景让十个线程同时竞争五份可用库存，具体获胜编号不固定。
3. `grader.py` 单独核验响应、库存、记录和评分文件的前后摘要。异常注入在更新库存后、记录预占前发生。`test_eval.py` 还检查缺失题号、数量类型、验收文件变更和交付版本漂移。Python 把布尔假和数字零判为相等。报告中的库存写成 `false` 时，评分器会标为待核实。
4. `compare.py` 同题交错跑两版。v1 预期在重复和冲突两题失败，v2 六题均通过程序检查。两版都未提供真实语义复核，程序通过后仍为 `pending`。费用未知使用 `null`。

想区分并发竞争和重复提交，可以单独运行 `python3 -m unittest -v test_eval.EvaluationTests.test_concurrent_retries_share_one_reservation`。这个测试给 v2 同一个编号的六次并发请求，预期收到六次成功响应，库存只减少 2 件，预占表里只有一行。它和 `compare.py` 中十个不同编号竞争库存的场景分别验证。

练习只验证一台机器上的事务、请求和判分逻辑。两份实现预先写好，测试里的语义复核是固定标签。文件摘要用于演练验收边界，生产流程还需要在独立受控环境中保存并执行可信验收代码。
