# 平台显示回放一致，为什么答案仍然错了？

把运行身份、发布版本、预算、证据和答案装入同一份记录。用两个部门的不同政策检查程序完成、轨迹相同与事实正确。

## 复现

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python run.py
python -m unittest discover -v
```

## 从代码里找证据

### 预算检查在检索之前

[`run.py · execute`](run.py)　预算未知或用尽都不放行。通过后只检索本部门与共享信息，记录实际检索模式。

### 绑定原始输入与发布

[`run.py · replay`](run.py)　回放先比对身份和版本，直接复用原决策。复现文本和来源只能说明行为一致。

### 核对每个事实

[`run.py · grounded`](run.py)　编号必须落在当前列表中，引用还要给出相同的时长。共享帮助页不能证明具体分钟数。

### 验证早停

[`test_platform.py · test_budget_and_version`](test_platform.py)　预算不足、身份错误或版本漂移时，检索计数保持不变，避免只看错误文本。

## 如何核对结果

下面是标准输出。另用 [`test_platform.py`](test_platform.py) 核对 4 项测试，诊断日志和测试耗时无需逐字匹配。

```text
dev 3 match invalid_citation
dev 1 match supported
ops 3 match invalid_citation
ops 1 match unsupported
```

## 关键测试

**同一份轨迹能完全重放，为什么还要复核答案？**

先让回放返回 match，再核对原答案得到 unsupported。把回答改成 10 分钟并切换引用编号，分别观察越界、支持和无依据。

[查看断言 · `PlatformTests.test_match_but_wrong`](test_platform.py#L17)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_platform.PlatformTests.test_match_but_wrong
```

## 换一个条件

先把引用编号从三改成一，再换成运维部身份。比较引用是否存在、内容是否相符与回放是否一致三个结果。

## 验证边界

使用内存控制面和预设决策，检索只选择样本，金额用整数计量。未访问真实向量库、供应商或计费系统。
