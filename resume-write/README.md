# 写入已完成，重启后还要再写一次吗？

发布说明已经入库，检查点还停在发送前。重启时怎样找回回执，并证明写工具只执行了一次？

## 复现

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python resume_write.py
python -m unittest discover -v
```

## 从代码里找证据

### 先读旧任务

[`resume_write.py · prepare`](resume_write.py)　R7 首次获得两步预算。恢复同一任务时，即使传入更大的上限，也只读已保存的余额。

### 在两次提交之间停下

[`resume_write.py · run`](resume_write.py)　先将状态写成 uncertain，再调用发布工具。把断点从 after_send 改成 before_send，存档相同，业务表却少一条记录。

### 核对独立回执

[`resume_write.py · publish`](resume_write.py)　以任务编号找业务记录，再比较正文。缺少回执或正文不同都转人工核查。回执一致时只补完成状态，避免再次写入。

### 检查调用次数

[`test_resume_write.py · test_reopen_after_commit`](test_resume_write.py)　测试关掉原连接，用另一条连接确认业务已写、状态未更新。恢复后检查实际发送次数，避免把主键冲突误当成没有重发。

## 如何核对结果

下面是标准输出。另用 [`test_resume_write.py`](test_resume_write.py) 核对 9 项测试，诊断日志和测试耗时无需逐字匹配。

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

把中断点从写入后移到写入前。检查两份存档为什么相同，再对照回执和实际调用次数。

## 验证边界

单执行者、临时 SQLite。两次提交之间用提前返回模拟中断，连接实际关闭后重开。没有演练并发接管或远程补偿。
