# 模型调用如何变成可控 Harness？

审查一个除法函数。先遇到超时，再收到格式正确的建议。检查什么时候消耗预算、谁决定返回动作。

## 复现

进入本目录，使用 Python 3.12 的独立环境。先安装当前示例的依赖。

```sh
python -m pip install -r requirements.txt
python harness.py
python -m unittest discover -v
```

## 从代码里找证据

### 装配一次只读审查

[`harness.py · OneTurnLoop`](harness.py)　先检查上下文预算和动作范围，再向适配器请求审查建议。动作只是一条数据。

### 看结束原因再看正文

[`harness.py · normalize`](harness.py)　Chat 的 length 和 Responses 的 incomplete 都要在解析 JSON 前拦截，避免把前半段当作完整动作。

### 用假时钟重演退避

[`harness.py · call_with_retry`](harness.py)　只处理超时和临时网络故障。首发计入次数，等待本身也消耗总时间。

### 把建议和执行分开

[`harness.py · AgentAction`](harness.py)　模型即便给出合法 JSON，也没有编辑权限。只放行有理由、置信度合规的只读建议。

### 让退避实际超时

[`test_harness.py · test_deadline_after_sleep`](test_harness.py)　替换等待函数，模拟调度晚醒。即使理论上的等待时间足够，也不能开始下一次请求。

## 如何核对结果

下面是标准输出。另用 [`test_harness.py`](test_harness.py) 核对 12 项测试，诊断日志和测试耗时无需逐字匹配。

```text
尝试 2 建议 run_tests 0.91
先确认除数为零的约定
```

## 关键测试

**退避前还有时间，醒来时已经超时，还能再发一次吗？**

用可控时钟模拟等待跨过截止时间。外层收到 TimeoutError，发送函数只被调用一次。单看最终异常会漏掉多发的一次请求。

[查看断言 · `HarnessTests.test_deadline_after_sleep`](test_harness.py#L74)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_harness.HarnessTests.test_deadline_after_sleep
```

## 换一个条件

把第二次回复中的 step 改为 edit，再提供一条好回复。检查第三条是否被读取，以及哪一层拒绝了编辑。

## 验证边界

内存替身模拟两种协议的文本分支。截止时间约束新尝试，不能强行中断已经发出的同步请求。不会真的运行测试或修改文件。
