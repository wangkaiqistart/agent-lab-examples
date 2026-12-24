# 照片、口述和视频各有一个数量，能直接写入实收吗？

先核对每条观察描述的业务字段与证据位置，再分开保留计划量、口述量、可见量和待复核的实收量。

## 复现

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python observations.py
python -m unittest discover -v
```

## 从代码里找证据

### 确认能回到原位置

[`observations.py · locatable`](observations.py)　框坐标要求右下角大于左上角。录音与视频区间要求结束晚于开始，来源必须存在。

### 不让数字相同掩盖字段不同

[`observations.py · review`](observations.py)　只有带原始位置且标作实收的记录才作为候选。即使只有一个候选也保留人工确认。

### 构造一致却无效的案例

[`test_observations.py · test_same_number`](test_observations.py)　三个数字相同但没有任何一条是实收，仍然必须保留未知值。

## 如何核对结果

下面是标准输出。另用 [`test_observations.py`](test_observations.py) 核对 3 项测试，诊断日志和测试耗时无需逐字匹配。

```text
原观察 ('needs_review', None)
表头修正后 ('needs_review', 18)
```

## 换一个条件

把三条记录都改成相同数字，仍保持三个不同字段。再加入有位置的实收条目，检查能否自动入账。

## 验证边界

输入是人工标注的 JSON，未执行 OCR、语音转写或视频识别。即使观察一致，程序也不执行真实入账。
