# 工具结果如何进入下一轮？

两次都答 144，怎样确认第二轮收到了计算结果？回放天气和乘法两道题，再把天气替身改成雨，对照下一次输入和回答。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/first-loop/)

相关笔记　[第一个 Agent 循环](https://agent.wwkq.top/kb/lesson/first-loop/) · [模型调用与网关复习清单](https://agent.wwkq.top/kb/lesson/model-review/)

## 复现

会读消息数组就够了。先分清谁提出调用、谁返回结果。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python replay_loop.py
python -m unittest discover -v
```

## 从代码里找证据

### 从两次提问开始

[`replay_loop.py · replay`](replay_loop.py)　记录两道题每轮的输入快照。脚本只指定第一次请求的工具，第二轮从实际收到的回执中取值。

### 把算式和答案分开核对

[`replay_loop.py · check_case`](replay_loop.py)　每题只允许调用一次指定工具。先逐项比对实参，再检查第二次输入中的计算结果和最终回答，避免只凭答案放行。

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

演示的标准输出如下。上面的测试命令在本目录共收集 11 项，关键用例见 [`test_replay.py`](test_replay.py)。

```text
{"cases": [{"tool": "get_weather", "answer": "北京晴", "ok": true}, {"tool": "run_python", "answer": "144", "ok": true}], "ok": true}
```

## 关键测试

**把乘法工具的返回值改成 21，第二轮还会说 144 吗？**

保持提问和脚本不变，只替换工具。断言最终文本为字符串“21”，能排除把常见答案写死在循环里的实现。

[查看断言 · `CompactTests.test_actual_tool_result`](test_replay.py#L107)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_replay.CompactTests.test_actual_tool_result
```

## 换一个条件

在临时副本的 scripted_reply 里只把北京改成上海，保留核对用的北京。运行 python replay_loop.py，报告应为 ok=false，退出码为 1。再看 test_repeated_keyword_is_not_an_exact_formula，12 × 1 也能命中两次“12”，但过不了完整实参检查。

## 验证边界

第一轮由脚本选择工具，第二轮从文本回执取值。天气是样本，计算只在临时目录执行两个审过的常量。临时目录不能隔离任意脚本。没有调用在线模型。

## 同一目录里的扩展练习

- [`python compact.py`](compact.py)　用两次预设回复算十二的平方。把第一次的参数换掉，看第二次是否读取了工具结果。

[可选的在线对照与费用提示](ONLINE.md)
