# 检索返回了现行政策，回答为什么仍然用错折扣？

在同一份工具记录上重跑两版选择逻辑。只更换筛选顺序，核对业务时间、客户范围和最终引用。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/policy-replay/)

相关笔记　[Agent 可观测性与回放](https://agent.wwkq.top/kb/lesson/policy-replay/)

## 复现

先认清一次任务的输入、工具记录和引用。比较策略时使用相同的历史材料。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python replay.py
python -m unittest discover -v
```

## 从代码里找证据

### 把开始和结束配在一起

[`replay.py · load`](replay.py)　核对运行和调用编号以及结束状态。记录不完整时不能把未完成当作空结果。

### 保持原始排序，先限制有效范围

[`replay.py · select_evidence`](replay.py)　这里用半开区间。把含当天的 validUntil 转成 end 时要加一天。旧政策最后有效日为 2024-12-31，end 是 2025-01-01，当天已经适用新政策。

### 复现再修正

[`test_replay.py · test_switch`](test_replay.py)　同一份记录，旧版优先相关性选中旧条款，修订版选中当期条款。过去的业务仍使用过去的政策。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 5 项，关键用例见 [`test_replay.py`](test_replay.py)。

```text
相关性优先 P-old 15%
适用性优先 P-current 10%
```

## 关键测试

**固定候选后，只改变日期，证据会在什么时候切换？**

在生效日比较旧逻辑和新逻辑，分别得到 P-old 与 P-current。前一天仍选旧政策，两版都过期后应返回空结果。

[查看断言 · `Replay.test_switch`](test_replay.py#L21)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_replay.Replay.test_switch
```

## 换一个条件

让同一客户依次在 2024-12-31 和 2025-01-01 提问，折扣应从 15% 变成 10%。保持候选不变，删除区域后应报错。空候选列表可以返回，缺失列表则必须拒绝。

## 验证边界

事件文件只保存调用和有序候选，业务日期与客户快照由调用方另传。未重新检索、请求模型或查询追踪服务。
