# 几份子任务报告能合成一个结论吗？

两人读到同一个断言却意见相反，另外两项分别缺证据和超时。程序如何保留可用发现，阻止提前交付？

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/review-merge/)

相关笔记　[子任务委托与结果验收](https://agent.wwkq.top/kb/lesson/review-merge/)

## 复现

先把各份报告按检查项分组。核对两条相反的意见是否针对同一版本和同一份证据。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python review_merge.py
python -m unittest discover -v
```

## 从代码里找证据

### 找出三种未决情况

[`review_merge.py · sample`](review_merge.py)　两人引用相同的 assert orders，分别说用户隔离已覆盖和未覆盖。明细检查引用了一行不存在的断言，性能任务超时。

### 核对分派与出处

[`review_merge.py · inspect_report`](review_merge.py)　按版本、约定问题和授权文件集合核对摘录。字面匹配仅说明内容存在，不能证明测试检查了订单属主。

### 让失败和争议各有去处

[`review_merge.py · merge`](review_merge.py)　先核对任务身份和执行结果，再按问题与主张归组。争议、超时和拒收独立列出，有一项未解就返回 hold。

### 颠倒提交顺序

[`test_review_merge.py · test_arrival_order_does_not_choose_winner`](test_review_merge.py)　三份报告的六种到达顺序都得到同一判定。补齐所有材料后仍需复核语义，不能直接宣告代码通过。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 12 项，关键用例见 [`test_review_merge.py`](test_review_merge.py)。

```text
整体 hold
冲突 用户隔离
未完成 {'perf': 'timeout'}
拒收 {'lines': 'no_evidence'}
```

## 关键测试

**先返回的审查报告能决定最终结论吗？**

对同一组报告枚举所有到达次序，保持事件、版本和文件不变。每次都对比完整汇总，避免排序变化改变冲突判定。

[查看断言 · `MergeTests.test_arrival_order_does_not_choose_winner`](test_review_merge.py#L33)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_review_merge.MergeTests.test_arrival_order_does_not_choose_winner
```

## 换一个条件

把第一人的“未覆盖”改成“有测试”，第二人仍写“已覆盖”。两句话可能表达相同判断，程序按字面分组，仍会列出两条主张。再交换到达顺序，核对冲突是否保持。

## 验证边界

报告与运行事件是合成数据，文件内容来自固定的内存快照。按原文字面识别不同说法，未调用子 Agent 或语义裁判。
