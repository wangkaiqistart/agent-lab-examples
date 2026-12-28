# 一次通过和每次通过，分别要看哪个数？

先判断一次提交有没有可用证据，再从重复试验中不放回抽样。把公式与逐项枚举对照，保留未知结果。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/trial-metrics/)

相关笔记　[Agent Eval 与 Trace](https://agent.wwkq.top/kb/lesson/trial-metrics/) · [黄金集、评测指标与模型裁判](https://agent.wwkq.top/kb/primer/golden-set/)

## 复现

先分清题目数与每题的尝试次数。用同一组结果手算两个分母。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python trials.py
python -m unittest discover -v
```

## 从代码里找证据

### 先问能否算有效尝试

[`trials.py · release_gate`](trials.py)　协议自测不计为模型成绩。程序检查失败时拒绝，版本不一致或评分缺失时等待证据。

### 算一次与每次

[`trials.py · summarize`](trials.py)　observed 用已知通过数除以全部试次，未知也进分母。只有全部试次都有结论，才计算抽样中至少一次通过（any）和全部通过（all）的比例。

### 用穷举校对公式

[`test_trials.py · test_enumerate`](test_trials.py)　在小规模样本上枚举所有成功失败排列和所有合法的抽样大小，逐个比较有理数结果。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 7 项，关键用例见 [`test_trials.py`](test_trials.py)。

```text
通过 3 / 总数 4，未知 0 observed=3/4 any=1 all=1/2
通过 3 / 总数 4，未知 1 observed=3/4 any=None all=None
协议自测 excluded
交付后又改过 pending
```

## 关键测试

**一次通过、一次未知，能继续计算多次尝试的成功概率吗？**

保留已观察到的通过占比 1/2，将至少一次成功和全部成功的估计同时留空。未知既不能删掉，也不能擅自补成失败。

[查看断言 · `Trials.test_unknown`](test_trials.py#L29)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_trials.Trials.test_unknown
```

## 换一个条件

把一次失败改成未知，检查两个组合指标是否停止计算。再给已通过测试的文件换版本，观察单次门禁。

## 验证边界

输入为固定评审标签。只计算给定样本的有限组合比例，没有运行在线裁判或推断未来通过概率。

## 同一目录里的扩展练习

- [`python golden.py`](golden.py)　四道题只有三次实际调用。比较所有题与只统计有调用题的工具选择正确率。
