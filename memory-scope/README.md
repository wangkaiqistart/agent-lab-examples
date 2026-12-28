# 同一句项目约定，什么时候必须重新核实？

在 SQLite 中保存带出处的知识条目。跨连接读取时，核对所属项目、有效区间、替代关系和冲突。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/memory-scope/)

相关笔记　[长期记忆与跨会话复用](https://agent.wwkq.top/kb/lesson/memory-scope/)

## 复现

先熟悉按用户和项目筛选记录的方式。核对读取时的权限和信息有效期。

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

演示的标准输出如下。上面的测试命令在本目录共收集 5 项，关键用例见 [`test_recall.py`](test_recall.py)。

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

运行 python -m unittest -v test_recall.Recall.test_atomic_replace。让新规则误用已存在的 old 编号，后半步插入失败。第 50 天仍能查到原有的 60 分钟。再看 test_conflict，同日有效的两种结论分别保留出处。

## 验证边界

项目范围由调用方提供，演示知识检索的筛选逻辑。样本中的日期为整数日，未连接外部插件或身份服务。
