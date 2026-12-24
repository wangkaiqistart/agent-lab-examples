# 单个 Token 只用两个专家，为什么还要准备八个专家的权重？

分别计算预算余量、一个注意力维度的加权值，以及两枚 Token 的激活参数并集。再把事实校验与训练奖励区分开。

## 复现

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python numbers_demo.py
python -m unittest discover -v
```

## 从代码里找证据

### 保留完整权重

[`numbers_demo.py · weighted`](numbers_demo.py)　先核对权重之和及向量长度，再计算一个维度的加权和。权重本身不是结论正确的概率。

### 先看每次，再取并集

[`numbers_demo.py · activated`](numbers_demo.py)　共享部分只计一次。不同 Token 访问不同的专家，整批涉及的参数会增加。

### 检查优化目标

[`numbers_demo.py · reward`](numbers_demo.py)　只奖励输出格式时，金额错误也能得分。把已知事实加入验收后，两份输出才有不同分数。

## 如何核对结果

下面是标准输出。另用 [`test_numbers.py`](test_numbers.py) 核对 4 项测试，诊断日志和测试耗时无需逐字匹配。

```text
注意力 26.0
单次与整批 40 60
格式分和事实分 (1, 0)
```

## 换一个条件

保持每枚 Token 激活两位专家，改变两枚 Token 选择的专家是否重叠。比较单次激活、整批涉及与全量参数。

## 验证边界

权重、专家和分值都由样本给定。程序只做标量教学计算，没有加载模型、训练权重或估算实际显存。
