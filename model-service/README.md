# 同一条模型路由怎么兼容两种请求？

用一个临时 SQLite 账本追踪 Chat 和 Responses 两个入口。对比路由切换、模型纠错、入口限额与流式失败。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/model-service/)

相关笔记　[LLM 统一模型调用服务](https://agent.wwkq.top/kb/lesson/model-service/)

## 复现

先分清调用方使用的模型别名和服务实际选中的路由。会看 HTTP 响应头即可跟踪本次请求。

进入本目录，使用 Python 3.12 的独立环境。先安装当前示例的依赖。

```sh
python -m pip install -r requirements.txt
python service.py
python -m unittest discover -v
```

## 从代码里找证据

### 先检查协议再决定顺序

[`router.py · candidates`](router.py)　从公开别名取出有序路由。过滤协议不兼容和仍在冷却的目标，不向客户端泄露候选地址。

### 把请求归一化

[`service.py · prepare_body`](service.py)　两个端点约定不同的任务字段。模板版本与变量均在访问上游前检查。

### 记录每一次真正的调用

[`service.py · call_json`](service.py)　每条路由有两次传输机会，格式纠正另算。先超时、再收到不合法的 risk、最后纠正成功，同一路由在账本里就有三条记录。

### 区分已发送和已完成

[`service.py · stream`](service.py)　首个增量发出后断线就返回失败帧。不把下一家返回的全文追加到当前回答。

### 独立查询持久记录

[`test_service.py · test_ledger`](test_service.py)　使用返回头中的请求编号核对三次上游尝试。读回实际供应商和模板版本，确认日志没有原始正文。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 15 项，关键用例见 [`test_service.py`](test_service.py)。

```text
建议 {"risk":"high"}
primary timeout v1
primary timeout v1
spare ok v1
```

## 关键测试

**一个请求最终成功，为什么数据库里有三条记录？**

模拟两次主路由超时和一次备用路由成功。逐行核对相同请求编号、模板 v2 和尝试顺序，再确认记录中没有待审的隐私正文。

[查看断言 · `ServiceTests.test_ledger`](test_service.py#L34)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_service.ServiceTests.test_ledger
```

## 换一个条件

把首选路由的协议从 both 改成 chat，重新发送 Responses 请求。只有 Chat 请求还能使用这条路由。

## 验证边界

只实现文本协议子集。上游由固定事件替代，限额和冷却仅在进程内生效。进入普通上游后，即使返回 422 或 503 也能凭 X-Request-ID 查账。入口拒绝没有上游尝试，不分配该编号。

## 同一目录里的扩展练习

- [`python client.py`](client.py)　用测试客户端发送请求，读回风险字段。
- [`python capabilities.py`](capabilities.py)　多次选路观察 2∶1 的首选次数。要求 JSON 时，fast 不再进入候选。
