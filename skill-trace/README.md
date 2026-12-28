# 看到一次读取 SKILL.md，能证明方法被执行了吗？

为订单审查准备一份技能说明。用任务、路径、正文、动作与报告分别核对选择、加载、执行和交付。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/skill-trace/)

相关笔记　[Skill 系统与按需加载](https://agent.wwkq.top/kb/lesson/skill-trace/)

## 复现

了解技能说明文件和执行记录的区别即可。先找出任务要求核对的具体行为。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python inspect_skill.py
python -m unittest discover -v
```

## 从代码里找证据

### 把描述和正文分开

[`inspect_skill.py · catalog`](inspect_skill.py)　读取受控样本的元数据，只把名称和用途送入目录，保留全文用于后续复核。

### 按同一任务串联事件

[`inspect_skill.py · evaluate`](inspect_skill.py)　按顺序检查选择、加载、行动与报告。名称、路径和正文须对应同一技能，缺字段的事件不推进阶段。

### 区分看起来相同的事件

[`test_trace.py · test_failed_or_wrong_read`](test_trace.py)　对照读取错误路径、工具失败和正文版本不符。三个反例都停在“已选择”。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 6 项，关键用例见 [`test_trace.py`](test_trace.py)。

```text
0 missing
1 selected
2 loaded
3 executed
4 reported
读取失败 selected
```

## 关键测试

**记录里出现过读取操作，能把技能状态升级为已读取吗？**

分别替换路径、把读取标为失败、返回过期内容。三组结果都停在 selected，避免把任意文件访问误认作目标技能的成功读取。

[查看断言 · `TraceChecks.test_failed_or_wrong_read`](test_trace.py#L16)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_trace.TraceChecks.test_failed_or_wrong_read
```

## 换一个条件

给检查清单再加一条 owner，阶段仍为 reported。再删掉 queries，阶段退到 loaded。集合只能说明检查项是否齐全，执行次数要另查原始事件。

## 验证边界

说明和报告模板是真实文件，事件是合成记录。验证的是可观察的步骤覆盖，无法由此推导真实模型的选择率或报告质量。
