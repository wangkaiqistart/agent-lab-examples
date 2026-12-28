# 两次回答一模一样，怎样看出有一次漏发了上下文？

用本地 HTTP 替身收集三份请求体。核对追问中的历史、工具回填次序和金额依据，再判断相同回复能证明什么。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/chat-history/)

相关笔记　[用 Python 完成一次对话请求](https://agent.wwkq.top/kb/primer/chat-request/) · [把任务规则写进 Prompt](https://agent.wwkq.top/kb/primer/prompt-rules/) · [推理提示与可验证的答案](https://agent.wwkq.top/kb/primer/reasoning/) · [用消息角色串起一轮工具调用](https://agent.wwkq.top/kb/primer/tool-messages/)

## 复现

能看懂 HTTP 请求体里的消息数组就可以开始。先写出第二次请求应包含哪几条历史消息。

进入本目录，使用 Python 3.12 的独立环境。先安装当前示例的依赖。

```sh
python -m pip install -r requirements.txt
python chat.py
python -m unittest discover -v
```

## 从代码里找证据

### 核对真正发出的请求

[`chat.py · ask`](chat.py)　检查 HTTP 状态和返回消息结构，把客户端发出的消息与模型回复分开保留。

### 用固定响应制造假阳性

[`chat.py · responder`](chat.py)　按调用次数返回文字，不读取订单内容。缺失历史时仍能返回看似正确的答案。

### 用标识符恢复工具顺序

[`alignment.py · align`](alignment.py)　回复可以乱序送达，按请求编号重新匹配。重复结果或漏回都不应当被拼入消息历史。

### 把事实和计算分开验收

[`amount.py · check`](amount.py)　数量和单价反过来也能得到相同的乘积。核对每项输入才能识别这种错误。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 5 项，关键用例见 [`test_history.py`](test_history.py)。

```text
各次发送消息数 [2, 4, 2]
回复相等 True 请求相等 False
```

## 关键测试

**两次回答一模一样，能说明两次都传了历史消息吗？**

比较替身收到的两份请求，只有一份包含 A7，但两次回复相同。应断言请求中实际出现的证据，避免从最终文本倒推上下文。

[查看断言 · `Messages.test_same_answer_missing_history`](test_history.py#L16)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_history.Messages.test_same_answer_missing_history
```

## 换一个条件

让替身始终返回同一个订单号，删去追问之前的消息。保留原来的答案断言，再加入针对请求内容的断言。

## 验证边界

请求只进入内存中的替身，回复由调用次序决定。能核对客户端送了什么，不能据此判断模型的记忆或推理能力。
