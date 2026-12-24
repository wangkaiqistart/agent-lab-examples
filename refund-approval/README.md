# 批了 30 元，为什么 300 元仍然会被拒绝？

把退款权限、申请金额与已批金额做 27 种组合。再模拟支付端已经受理，但调用方还没有收到回执。

## 复现

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python approval.py
python -m unittest discover -v
```

## 从代码里找证据

### 先核对可信输入

[`approval.py · before_tool_call`](approval.py)　调用方由 Host 提供。模型只能填订单和金额等业务参数，不能写入权限或审批状态。

### 绑定动作和批准范围

[`approval.py · consume`](approval.py)　票据关联租户、用户、业务键和参数。先核对期限与内容，只有完全匹配才领取。

### 区分重新提交和新意图

[`approval.py · invoke`](approval.py)　同键同参数可读回旧受理状态，改金额必须拒绝。写入成功但回执丢失时仅发起核对。

### 让两个线程同时提交

[`test_approval.py · test_race`](test_approval.py)　两条返回路径可以不同，但同一张批准票最多产生一条业务记录，处理次数也只能是一次。

## 如何核对结果

下面是标准输出。另用 [`test_approval.py`](test_approval.py) 核对 7 项测试，诊断日志和测试耗时无需逐字匹配。

```text
组合 27 实际受理 2
300 APPROVAL_REQUIRED 处理次数 0
30 UNKNOWN 处理次数 1
30 ALREADY_ACCEPTED 处理次数 1
300 KEY_CONFLICT 处理次数 1
```

## 关键测试

**两个执行者同时提交同一份审批凭据，会受理两次退款吗？**

不预设谁先完成。两次结果应各有一个 ACCEPTED 和 ALREADY_ACCEPTED，处理器调用与受理记录均只有一次。只检查两个返回码会漏掉重复写入。

[查看断言 · `TestApproval.test_race`](test_approval.py#L56)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_approval.TestApproval.test_race
```

## 换一个条件

把 30 元改成 300 元，重复消费审批，再切换到同键不同参数。检查拒绝码、受理记录与 handler 计数。

## 验证边界

单进程合成订单，整数金额单位为元。只操作内存，未执行真实支付。锁覆盖单实例，跨服务场景还需在业务侧核对申请键和回执。
