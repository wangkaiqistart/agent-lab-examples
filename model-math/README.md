# 单个 Token 只用两个专家，为什么还要准备八个专家的权重？

分别计算预算余量、一个注意力维度的加权值，以及两枚 Token 的激活参数并集。再把事实校验与训练奖励区分开。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/model-math/)

相关笔记　[Token、上下文与模型选择](https://agent.wwkq.top/kb/primer/context-window/) · [Transformer 与自注意力](https://agent.wwkq.top/kb/primer/self-attention/) · [稠密模型与混合专家模型](https://agent.wwkq.top/kb/primer/mixture-of-experts/) · [预训练、监督微调与强化学习](https://agent.wwkq.top/kb/primer/training/)

## 复现

会做加权求和即可。把模型包含的全部专家与一次计算选中的专家分开数。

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

演示的标准输出如下。上面的测试命令在本目录共收集 14 项，关键用例见 [`test_numbers.py`](test_numbers.py)。

```text
注意力 26.0
单次与整批 40 60
格式分和事实分 (1, 0)
```

## 关键测试

**金额字段类型正确，就能给满分吗？**

目标金额为 18。数字 80 只能通过格式评分，字符串“18”两项都不通过，数字 18 才同时满足格式与数值要求。

[查看断言 · `Intuition.test_wrong_value`](test_numbers.py#L35)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_numbers.Intuition.test_wrong_value
```

## 换一个条件

保持每枚 Token 激活两位专家，改变两枚 Token 选择的专家是否重叠。比较单次激活、整批涉及与全量参数。

## 验证边界

这里有八位专家，每位 10 个单位，另有共享的 20 个单位。比较其他设置时要按对应的专家数和大小重算。只做标量计算，不训练模型或估算显存。

## 同一目录里的扩展练习

- [`python attention.py`](attention.py)　两个位置等权，值 10 和 30 得到 20。再用 test_attention.py 检查累计概率恰好达到 80% 时保留几项。
- [`python learning_signals.py`](learning_signals.py)　对比训练时要预测的位置和核对金额时使用的奖励。
