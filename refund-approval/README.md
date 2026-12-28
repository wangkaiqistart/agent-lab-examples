# 批了 30 元，为什么 300 元仍然会被拒绝？

把退款权限、申请金额与已批金额做 27 种组合。再模拟支付端已经受理，但调用方还没有收到回执。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/refund-approval/)

相关笔记　[工具治理与权限](https://agent.wwkq.top/kb/lesson/refund-approval/) · [Agent 自主性的五个层级](https://agent.wwkq.top/kb/primer/autonomy/) · [低代码与全代码的选择](https://agent.wwkq.top/kb/primer/low-code/)

## 复现

先分清业务申请键和批准票据。票据重发时，原申请键可以保持不变。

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

演示的标准输出如下。上面的测试命令在本目录共收集 9 项，关键用例见 [`test_approval.py`](test_approval.py)。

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

同一订单首次申请 R7 退 30 元，余额 369 元。给 R7 补发票据，余额仍为 369 元。另提 R8 退 30 元，取得单独批准后才会降到 339 元。

## 验证边界

本例以整数元计价，申请键是租户、用户和 R7 的组合。对应单文件练习以整数分计价，按用户与申请号 R1 查回执。两者都把申请号与批准票据分开。锁只保护当前实例，未调用支付系统。
