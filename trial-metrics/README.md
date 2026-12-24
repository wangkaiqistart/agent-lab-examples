# 一次通过和每次通过，分别要看哪个数？

先判断一次提交有没有可用证据，再从重复试验中不放回抽样。把公式与逐项枚举对照，保留未知结果。

## 复现

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python trials.py
python -m unittest discover -v
```

## 从代码里找证据

### 先问能否算有效尝试

[`trials.py · release_gate`](trials.py)　协议自测不计为模型成绩。程序检查失败时拒绝，版本不一致或评分缺失时等待证据。

### 算一次与每次

[`trials.py · summarize`](trials.py)　从全部组合中扣除全失败组合，得到至少一次成功。全成功单独计算，分母是同一批组合。

### 用穷举校对公式

[`test_trials.py · test_enumerate`](test_trials.py)　在小规模样本上枚举所有成功失败排列和所有合法的抽样大小，逐个比较有理数结果。

## 如何核对结果

下面是标准输出。另用 [`test_trials.py`](test_trials.py) 核对 4 项测试，诊断日志和测试耗时无需逐字匹配。

```text
fail observed=3/4 any=1 all=1/2
unknown observed=3/4 any=None all=None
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
