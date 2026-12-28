# 模型调用如何变成可控 Harness？

模型替身先超时，再给出审查 divide 的建议。检查程序在哪一步用掉一次请求、在哪一步拒绝编辑。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/model-harness/)

相关笔记　[模型调用与 Harness 基础](https://agent.wwkq.top/kb/lesson/model-harness/)

## 复现

先看懂一条模型回复和一次函数调用。这里把它们拆开，单独检查每一步的输入。

进入本目录，使用 Python 3.12 的独立环境。先安装当前示例的依赖。

```sh
python -m pip install -r requirements.txt
python harness.py
python -m unittest discover -v
```

## 从代码里找证据

### 装配一次只读审查

[`harness.py · OneTurnLoop`](harness.py)　发出请求前检查预算和参数。收到回复后才校验动作，建议不会触发执行。

### 看结束原因再看正文

[`harness.py · normalize`](harness.py)　Chat 必须正常结束。Responses 仅接收已提取的纯文本样本，出现原始 output 就拒绝，完整遍历见工单工程。

### 用假时钟重演退避

[`harness.py · call_with_retry`](harness.py)　只处理超时和临时网络故障。首发计入次数，等待本身也消耗总时间。

### 把建议和执行分开

[`harness.py · AgentAction`](harness.py)　模型即便给出合法 JSON，也没有编辑权限。只放行有理由、置信度合规的只读建议。

### 让退避实际超时

[`test_harness.py · test_deadline_after_sleep`](test_harness.py)　替换等待函数，模拟调度晚醒。即使理论上的等待时间足够，也不能开始下一次请求。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 15 项，关键用例见 [`test_harness.py`](test_harness.py)。

```text
尝试 2 建议 run_tests 0.91
先确认除数为零的约定
```

## 关键测试

**退避前还有时间，醒来时已经超时，还能再发一次吗？**

用可控时钟模拟等待跨过截止时间。外层收到 TimeoutError，发送函数只被调用一次。单看最终异常会漏掉多发的一次请求。

[查看断言 · `HarnessTests.test_deadline_after_sleep`](test_harness.py#L116)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_harness.HarnessTests.test_deadline_after_sleep
```

## 换一个条件

让首发超时，把第二份建议的 step 改成 edit，第三份恢复正常。运行 test_second_attempt_invalid_action_ends_the_run，检查为什么只发送两次。

## 验证边界

内存替身模拟两种协议的文本分支。截止时间约束新尝试，不能强行中断已经发出的同步请求。本实验会运行自身的单元测试，不会执行模型建议的测试或改动被审查的文件。

想从除法审查换到工单分流，打开[工单与修改计划](https://agent.wwkq.top/kb/lesson/model-harness/)。两份示例分别验证只读建议和业务审批，工单工程位于仓库根目录下的 `lessons/model-harness/example/`。
