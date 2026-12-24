# 同一句项目约定，什么时候必须重新核实？

在 SQLite 中保存带出处的知识条目。跨连接读取时，核对所属项目、有效区间、替代关系和冲突。

## 复现

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python recall.py
python -m unittest discover -v
```

## 从代码里找证据

### 写入可追溯事实

[`recall.py · remember`](recall.py)　同一项目内用唯一编号定位知识。新增时缩短旧规则的有效区间，两次写入在同一事务中完成。

### 在给定日期重新判定

[`recall.py · recall`](recall.py)　先限定项目、主题和有效区间，再看现行记录是否相互矛盾。到期日当天不能继续沿用旧值。

### 验证替代失败

[`test_recall.py · test_atomic_replace`](test_recall.py)　让新编号重复，确认插入失败后旧规则的到期日也会一起回滚。

## 如何核对结果

下面是标准输出。另用 [`test_recall.py`](test_recall.py) 核对 4 项测试，诊断日志和测试耗时无需逐字匹配。

```text
29 ('found', [('30 分钟', 'policy-old.md')])
30 ('found', [('60 分钟', 'policy-new.md')])
100 ('missing', [])
```

## 关键测试

**同一个时长键，在生效边界应该读到哪一条？**

仓储范围在时刻 29 读到 30 分钟，时刻 30 切为 60 分钟，时刻 100 已缺失。计费范围在时刻 30 仍是 5 分钟。

[查看断言 · `Recall.test_scope_and_time`](test_recall.py#L19)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_recall.Recall.test_scope_and_time
```

## 换一个条件

把新约定的生效日提前一天，再让两条相反结论同时有效。观察结果会自动选新记录，还是停下来标记冲突。

## 验证边界

项目范围由调用方提供，演示知识检索的筛选逻辑。样本中的日期为整数日，未连接外部插件或身份服务。
