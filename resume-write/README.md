# 写入已完成，重启后还要再写一次吗？

发布说明已经入库，检查点还停在发送前。重启时怎样找回回执，并证明写工具只执行了一次？

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/resume-write/)

相关笔记　[状态机与 Checkpoint](https://agent.wwkq.top/kb/lesson/resume-write/) · [任务中断与恢复](https://agent.wwkq.top/kb/lesson/loop-recovery/)

## 复现

先区分任务进度和业务回执。恢复时两份记录可能停在不同位置。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python resume_write.py
python -m unittest discover -v
```

## 从代码里找证据

### 先读旧任务

[`resume_write.py · prepare`](resume_write.py)　R7 首次获得两步预算。恢复同一任务时，即使传入更大的上限，也只读已保存的余额。 从 SQLite 重读时仍要检查余额。负数或小数意味着存档异常，不能继续扣减。

### 在两次提交之间停下

[`resume_write.py · run`](resume_write.py)　先将状态写成 uncertain，再调用发布工具。把断点从 after_send 改成 before_send，存档相同，业务表却少一条记录。

### 核对独立回执

[`resume_write.py · publish`](resume_write.py)　发布记录单独提交，不和检查点共用事务。恢复时由 run 按任务编号回读，再比对正文。缺少回执或正文不同都转人工核查。

### 检查调用次数

[`test_resume_write.py · test_reopen_after_commit`](test_resume_write.py)　测试关掉原连接，用另一条连接确认业务已写、状态未更新。恢复后检查实际发送次数，避免把主键冲突误当成没有重发。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 11 项，关键用例见 [`test_resume_write.py`](test_resume_write.py)。

```text
interrupted 发布记录 1
completed 发布记录 1
already_done 发布记录 1
没有回执 needs_review
```

## 关键测试

**业务已经写入，检查点却还显示结果不明，重启后要再发一次吗？**

在发送后中断并重开 SQLite，先核对业务行和 uncertain 状态。恢复后任务完成，而发送函数在两次启动中合计只调用一次。

[查看断言 · `ResumeTests.test_reopen_after_commit`](test_resume_write.py#L33)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_resume_write.ResumeTests.test_reopen_after_commit
```

## 换一个条件

把初始预算从 2 改成 1，写后中断，再以 999 恢复。状态为 budget_exhausted，业务表已有一行。新任务给 0 步也会耗尽，业务表却是空的。比较 test_budget_survives_restart 和 test_zero_budget。

## 验证边界

单执行者、临时 SQLite。两次提交之间用提前返回模拟中断，连接实际关闭后重开。没有演练并发接管或远程补偿。
