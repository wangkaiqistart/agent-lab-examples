# 双人审批中，后一次通过能否覆盖前一次拒绝？

把四项检查和两次人工决定写进 LangGraph 的 SQLite 检查点。每次恢复都重新打开数据库，逐一核对四种组合。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/interrupt-resume/)

相关笔记　[LangGraph 与 Agent 编排](https://agent.wwkq.top/kb/lesson/interrupt-resume/)

## 复现

建议先了解状态图中的节点和边。跟踪同一任务的暂停位置和恢复输入。

进入本目录，使用 Python 3.12 的独立环境。先安装当前示例的依赖。

```sh
python -m pip install -r requirements.txt
python release_graph.py
python -m unittest discover -v
```

## 从代码里找证据

### 先确认四项证据够不够

[`release_graph.py · collect_checks`](release_graph.py)　固定四个检查名，缺项、重复、失败都不能进入审批。通过只意味着可以转交人工。

### 暂停点要能重入

[`release_graph.py · approval`](release_graph.py)　由 interrupt 返回占位请求。恢复时重新执行这个节点，所以写动作放在独立节点中。

### 完整检查两次决定

[`release_graph.py · route_approval`](release_graph.py)　先核对角色、版本和决策类型。程序记录两次意见供审计，任何一次拒绝都防止进入预发。

### 重开同一条执行记录

[`release_graph.py · advance`](release_graph.py)　每次调用重建图，打开相同的 SQLite 文件。恢复前检查下一节点，避免把旧决定交给另一个角色。

### 把暂停事件对回检查点

[`test_release.py · test_interrupt_payload_matches_the_persisted_next_node`](test_release.py)　用 stream_mode="updates" 读取 __interrupt__。暂停值里的 role 先是 lead，再是 security，应与检查点 next 一致。两次批准后 next 为空，预发计数为 1。此时重复恢复会被拒绝。

### 用真实检查点跑完四组输入

[`test_release.py · test_matrix`](test_release.py)　检查每次恢复前的节点和恢复后的预发计数，验证拒绝不会被后一次通过抹去。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 6 项，关键用例见 [`test_release.py`](test_release.py)。

```text
True True 仅末票 True 整体 await_canary 预发 1
True False 仅末票 False 整体 rejected 预发 0
False True 仅末票 True 整体 rejected 预发 0
False False 仅末票 False 整体 rejected 预发 0
```

## 关键测试

**负责人拒绝后，安全审核人通过能覆盖前一票吗？**

在同一张工单上重开检查点，先提交拒绝，再提交同意。最终状态必须为 rejected，不能只读取最后一张票。

[查看断言 · `ReleaseTests.test_refusal_cannot_be_overridden`](test_release.py#L64)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_release.ReleaseTests.test_refusal_cannot_be_overridden
```

## 换一个条件

技术负责人拒绝、安全负责人同意时，对照只看最后一条意见的实现和检查全部意见的实现。检查预发计数是否为零。

## 验证边界

运行真实的本地状态图和 SQLite 存储。构建检查、批准意见及发布动作是合成输入，不连接部署平台。实际使用还需可信的身份校验。

## 同一目录里的扩展练习

- [`python review.py`](review.py)　第一位拒绝，第二位批准。恢复后结论仍为拒绝。
