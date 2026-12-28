# 平台显示回放一致，为什么答案仍然错了？

先校验任务预算，再记录身份、发布版本、检索模式、证据与答案。两次轨迹相同，能证明引用支持答案吗？

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/platform-replay/)

相关笔记　[生产级 Agent 平台](https://agent.wwkq.top/kb/lesson/platform-replay/)

## 复现

先了解检索、引用与回答的关系。读日志时分别检查过程能否复现、答案能否被证据支持。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python run.py
python -m unittest discover -v
```

## 从代码里找证据

### 先检查任务、版本和预算

[`run.py · execute`](run.py)　任务编号与发布版本必须是非空白字符串。预算未知或用尽都不放行。通过后只检索本部门与共享信息，记录实际检索模式。

### 绑定原始输入与发布

[`run.py · replay`](run.py)　回放先比对身份和版本，直接复用原决策。复现文本和来源只能说明行为一致。

### 核对每个事实

[`run.py · grounded`](run.py)　编号必须落在当前列表中，引用还要给出相同的时长。共享帮助页不能证明具体分钟数。

### 验证早停

[`test_platform.py · test_budget_and_version`](test_platform.py)　预算不足、身份错误或版本漂移时，检索计数保持不变，避免只看错误文本。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 6 项，关键用例见 [`test_platform.py`](test_platform.py)。

```text
dev 3 match invalid_citation
dev 1 match supported
ops 3 match invalid_citation
ops 1 match unsupported
```

## 关键测试

**同一份轨迹能完全重放，为什么还要复核答案？**

先让回放返回 match，再核对原答案得到 unsupported。把回答改成 10 分钟并切换引用编号，分别观察越界、支持和无依据。

[查看断言 · `PlatformTests.test_match_but_wrong`](test_platform.py#L18)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_platform.PlatformTests.test_match_but_wrong
```

## 换一个条件

先把引用编号从三改成一，再换成运维部身份。比较引用是否存在、内容是否相符与回放是否一致三个结果。

## 验证边界

这里用内存记录和预设回答，每次检索占一个预算单位，余额由调用方提供。版本冲突抛出 ValueError("REPLAY_VERSION_MISMATCH")。HTTP 示例在接口层返回 409，本程序没有启动服务。
