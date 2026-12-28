# 模型说完成时，程序还要查什么？

同一份只有标题的登录说明，用两种交付条件验收。分别追踪重复动作、轮数上限和内容缺口。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/loop-stop/)

相关笔记　[从 Tool Agent 到 Agent Loop](https://agent.wwkq.top/kb/lesson/loop-stop/) · [什么是 AI Agent？](https://agent.wwkq.top/kb/primer/task-agent/) · [概述](https://agent.wwkq.top/kb/lesson/orchestration-overview/) · [循环终止与死循环识别](https://agent.wwkq.top/kb/lesson/loop-termination/) · [用 pi 实现 Codebase Agent](https://agent.wwkq.top/kb/lesson/pi-codebase-agent/) · [从业务 SOP 到 TDD 验收](https://agent.wwkq.top/kb/lesson/sop-testing/) · [Agent 循环与编排复习清单](https://agent.wwkq.top/kb/lesson/orchestration-review/)

## 复现

先理解同一轮的模型消息与工具结果。运行前列出交付一份登录说明所需的证据。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python guard.py
python -m unittest discover -v
```

## 从代码里找证据

### 按内容判定动作是否相同

[`guard.py · fingerprint`](guard.py)　对象键顺序不重要，数组顺序仍要保留。统计覆盖本次运行的全部历史。

### 对照弱检查与内容检查

[`guard.py · missing`](guard.py)　只看读过的文件和交付路径会放行空标题。严格模式逐项核对登录路由、服务和签发逻辑。

### 记录结束原因

[`guard.py · run`](guard.py)　先核对预算和取消，再分派动作。提前给出 Final 时向下一轮提供缺项，避免把协议终止当成交付。

### 看最后一轮的优先级

[`test_guard.py · test_title_only`](test_guard.py)　把相同的五步分别放进五轮、六轮的预算，明确哪个结果由轮数触发，哪个来自内容检查。

### 把三处缺项补进正文

[`test_guard.py · test_repair_after_early_final`](test_guard.py)　运行 python -m unittest -v test_guard.GuardTests.test_repair_after_early_final。第五轮首次提交被拒，第六轮补写三条关系和来源，第七轮再提交。上限为八轮时严格模式也能通过。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 5 项，关键用例见 [`test_guard.py`](test_guard.py)。

```text
轮数 5 核对正文 False MAX_TURNS_EXCEEDED ('write', 4)
轮数 6 核对正文 False COMPLETED ('write', 4)
轮数 6 核对正文 True INCOMPLETE ('FINAL_REJECTED', ['缺少 route 的关系和来源', '缺少 service 的关系和来源', '缺少 session 的关系和来源'])
```

## 关键测试

**只有“登录”标题的报告，能让循环正常结束吗？**

同一段轨迹在宽松模式下六轮即可完成，五轮会耗尽预算。改用内容校验后出现 FINAL_REJECTED，能区分轮数不足和交付物不合格。

[查看断言 · `GuardTests.test_title_only`](test_guard.py#L14)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_guard.GuardTests.test_title_only
```

## 换一个条件

依次执行四次搜索，中间插入一次不同的关键词。把最后一条的字段逆序，观察它能否绕过第三次相同动作的限制。

## 验证边界

固定动作序列和内存文件。正文检查按材料中的三条关系逐字对照，不提供通用语义判分。

[进入 pi 0.84.4 的 TypeScript 实验](pi/README.md)，核对八轮回复、七次工具执行和实际写出的文件。这里的 Python 断言只覆盖停止策略。
