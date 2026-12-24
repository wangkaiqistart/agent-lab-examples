# 工具结果如何进入下一轮？

同样回答 144，怎么证明模型真的看到了计算结果？回放天气和乘法两个任务，直接检查第二次模型输入。

## 复现

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python replay_loop.py
python -m unittest discover -v
```

## 从代码里找证据

### 从两次提问开始

[`replay_loop.py · replay`](replay_loop.py)　先收集每轮入参快照，再把天气和乘法两组预设回复交给真实循环。最终答案和工具入参分别校验。

### 看回填发生在哪一轮

[`agent_loop_demo.py · agent_loop`](agent_loop_demo.py)　请求先写进历史，处理器结果随后写回。下一次模型请求前，历史里必须已经有了这条结果。

### 区分两种消息结构

[`agent_loop_demo.py · to_llm`](agent_loop_demo.py)　内部 toolResult 包含调用标识。这个纯文本教学接口把工具名和详情改写成一条 user 消息，不代表原生工具协议。

### 核对实际输出

[`sandbox_runner.py · run_python_in_sandbox`](sandbox_runner.py)　只选择固定算式，先检查退出状态，再读标准输出。临时目录用于回收文件，不能当安全边界。

### 找出判分盲区

[`eval_runner.py · arguments_match_contains`](eval_runner.py)　字符串中的一处 12 可以同时满足两次包含判断。测试要另外检查算式和计算结果。

### 让重复请求有终点

[`test_replay.py · test_bound`](test_replay.py)　替身一直要查天气时，程序在第八次调用后停止。工具成功无法证明目标已经完成。

## 如何核对结果

下面是标准输出。另用 [`test_replay.py`](test_replay.py) 核对 5 项测试，诊断日志和测试耗时无需逐字匹配。

```text
{"cases": [{"tool": "get_weather", "answer": "北京晴", "ok": true}, {"tool": "run_python", "answer": "144", "ok": true}], "ok": true}
```

## 关键测试

**把乘法工具的返回值改成 21，第二轮还会说 144 吗？**

保持提问和脚本不变，只替换工具。断言最终文本为字符串“21”，能排除把常见答案写死在循环里的实现。

[查看断言 · `CompactTests.test_actual_tool_result`](test_replay.py#L47)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_replay.CompactTests.test_actual_tool_result
```

## 换一个条件

把乘法改成 12 × 1，观察为什么字符串检查仍会放行，再对比独立的参数和输出断言。

## 验证边界

替身依次给出固定回复，天气是样本。只在临时目录执行两个审过的常量，不能隔离任意脚本。没有调用在线模型。

[可选的在线对照与费用提示](ONLINE.md)
