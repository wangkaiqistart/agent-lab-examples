# 两个人都从旧草稿开始编辑，谁能保存？

用文件数据库重开连接，重放缓存回填和版本冲突。确认旧读者不能覆盖新正文。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/draft-store/)

相关笔记　[用数据库保存事实，用缓存加速读取](https://agent.wwkq.top/kb/primer/persistence/)

## 复现

先熟悉版本号和条件更新。让两位编辑者都从同一个旧版本开始保存。

进入本目录，使用 Python 3.12 的独立环境。先安装当前示例的依赖。

```sh
python -m pip install -r requirements-dev.txt
python check_restart.py
python -m pytest -q
```

## 从代码里找证据

### 确定依赖边界

[`storage.py · create_app`](storage.py)　给每个测试新建数据库和缓存，避免上一条用例留下状态。服务生命周期结束后释放连接。

### 先从持久层拿版本

[`storage.py · read`](storage.py)　只读取与当前版本配对的缓存。缓存不可用时回到数据库取正文。

### 把冲突判定交给一次写入

[`storage.py · edit`](storage.py)　将预期版本写进更新条件。若未修改目标记录，再根据资源是否存在区分冲突和缺失。

### 对照更新结果

[`test_storage.py · test_old_refill_and_conflict`](test_storage.py)　模拟旧读者延迟回填。再次使用过期版本编辑时应明确失败，不能把 HTTP 返回成功当成竞争已经消失。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 20 项，关键用例见 [`test_storage.py`](test_storage.py)。

```text
临时服务已就绪
临时服务已就绪
跨进程读回周六 v2，拒绝 v1 的覆盖请求。
```

## 关键测试

**旧缓存被迟到的请求重新填回，能覆盖已保存的新草稿吗？**

把正文更新为“周六”后手动填回旧键。带 v1 的迟到写入应返回 409，随后从数据库读到“周六”与 v2，下一次才命中新缓存。

[查看断言 · `test_old_refill_and_conflict`](test_storage.py#L76)。在当前目录单独运行这项测试。

```sh
python -m pytest -q test_storage.py::test_old_refill_and_conflict
```

## 换一个条件

手动填回旧版本的缓存，再读新草稿。对照 X-Source 和 SELECT，命中缓存能省去正文查询，仍需查版本。

## 验证边界

测试使用临时 SQLite 和可控的缓存替身。Compose 配置用于另行启动独立服务，单元测试无法证明多实例一致性。

[本机启动、HTTP 检查与容器实验](SERVICE.md)
