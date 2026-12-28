# 两路召回都排第二，为什么融合后能排第一？

用手工向量、词频和倒数排名融合追踪正确节点。对比 Hit 和 Recall，检查引用编号正确但时长错误的回答。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/retrieval-rank/)

相关笔记　[RAG 检索与重排](https://agent.wwkq.top/kb/lesson/retrieval-rank/)

## 复现

需要了解向量相似度与关键词匹配。合并前先分别列出两路结果的名次。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python rank.py
python -m unittest discover -v
```

## 从代码里找证据

### 先在同一条路里打分

[`rank.py · bm25`](rank.py)　按包含词项的文档数衡量稀有程度，按长度修正词频。只保留分数大于零的文档。

### 把两种分数转换成名次

[`rank.py · rrf_fuse`](rank.py)　每一路每个节点只计一次，每次贡献一除以常数加名次的和。同分按文档编号排序。

### 把命中和找全分开

[`rank.py · metrics`](rank.py)　一个问题需要两份证据，只找到一份时命中为一，召回率只有一半。

### 引用还要支持具体结论

[`rank.py · verify`](rank.py)　用人工标注的对象和时长核对回答。越界编号与编号有效但事实不符返回不同原因。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 7 项，关键用例见 [`test_rank.py`](test_rank.py)。

```text
词项 ['C'] 点积 ['B', 'A', 'C']
指定榜单融合 [('B', 0.03226), ('A', 0.01639), ('C', 0.01639)]
需要 A 和 B，取一条 (1, 0.5)
1 30 supported
1 60 unsupported
9 30 out_of_range
```

## 关键测试

**引用编号和数值都对，为什么答案仍可能无依据？**

把登录时长 30 分钟用来回答支付时长，判定应为 unsupported。再分别测试越界编号和正确对象，确保三种结果能区分。

[查看断言 · `Rank.test_right_index_wrong_claim`](test_rank.py#L43)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_rank.Rank.test_right_index_wrong_claim
```

## 换一个条件

用 [B,A]、[A,B] 两榜融合，再交换传入次序。两份文档同分，按编号升序，第一名两次都应为 A。再删掉两榜里的 A，扩大窗口也无法找回。

## 验证边界

词条已分好，二维向量由人工给出。计算了真实排序、融合与标注匹配，未调用嵌入服务、生成模型或神经重排器。
