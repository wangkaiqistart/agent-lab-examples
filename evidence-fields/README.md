# 照片、口述和视频各有一个数量，能直接写入实收吗？

先核对每条观察描述的业务字段与证据位置，再分开保留计划量、口述量、可见量和待复核的实收量。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/evidence-fields/)

相关笔记　[把图片、声音和视频变成可核对的记录](https://agent.wwkq.top/kb/primer/multimodal/)

## 复现

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python observations.py
python -m unittest discover -v
```

## 从代码里找证据

### 确认能回到原位置

[`observations.py · locatable`](observations.py)　框坐标要求右下角大于左上角，录音或视频的结束时间必须晚于开始。这里仅检查来源标识和位置格式，不访问原文件。

### 不让数字相同掩盖字段不同

[`observations.py · review`](observations.py)　只有带原始位置且标作实收的记录才作为候选。即使只有一个候选也保留人工确认。

### 构造一致却无效的案例

[`test_observations.py · test_same_number`](test_observations.py)　三个数字相同但没有任何一条是实收，仍然必须保留未知值。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 7 项，关键用例见 [`test_observations.py`](test_observations.py)。

```text
原观察 ('needs_review', None)
表头修正后 ('needs_review', 18)
```

## 关键测试

**同一单据出现两个不同的实收候选，系统应选择哪一个？**

把第一条观察改为实收，得到待复核候选 18。再把第二条也改为实收，结果转为 conflict 并将结果中的候选置空，避免擅自选择较大数字。

[查看断言 · `Evidence.test_conflict`](test_observations.py#L54)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_observations.Evidence.test_conflict
```

## 换一个条件

把三条记录都改成相同数字，仍保持三个不同字段。再加入有位置的实收条目，检查能否自动入账。

## 验证边界

每组输入只含一张运单，数量单位均为箱。数据来自人工标注，未执行 OCR、转写或视频识别。候选值为 0 表示有零箱的记录，缺少实收记录则保留未知。
