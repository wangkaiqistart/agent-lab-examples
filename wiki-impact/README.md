# 修改一份规则，哪些页面要重新核对？

从页面的引用清单反查直接和间接影响。演练起草期间输入变化、循环引用和新规则与旧实现分歧。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/wiki-impact/)

相关笔记　[LLM Wiki 与知识资产治理](https://agent.wwkq.top/kb/lesson/wiki-impact/)

## 复现

把页面间的引用看成有方向的边。先手推一遍谁直接引用了被改动的页面。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python impact.py
python -m unittest discover -v
```

## 从代码里找证据

### 固定起草时看到的输入

[`impact.py · fingerprint`](impact.py)　对内容字节计算摘要。发布前用当前内容重算，只有版本一致才继续评审。

### 从来源反向走到页面

[`impact.py · affected`](impact.py)　把“本页依赖谁”转成“谁需要我”。逐层扩展，已访问集合避免循环引用。

### 规则和实现分别验算

[`session.py · refresh_expiry`](session.py)　来源给出六十分钟，运行函数仍只增加一千八百秒。应保留差异，等待确认。

### 制造双向引用

[`test_impact.py · test_cycle`](test_impact.py)　加入回边后，问答仍只出现在第一层，间接影响仍能查全。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 4 项，关键用例见 [`test_impact.py`](test_impact.py)。

```text
待核对 [['会话', '类型对照', '问答'], ['导读', '技术页']]
起草期间变化 ['登录规则']
当前实现 1900 现行规则 3700
```

## 关键测试

**来源内容变化与来源消失，都能被清单发现吗？**

让 a 改变内容，删除原本为空文件的 b，保留 c。差异应精确列出 a 和 b，不能把缺失文件当成空文件。

[查看断言 · `Impact.test_drift`](test_impact.py#L26)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_impact.Impact.test_drift
```

## 换一个条件

让导读和问答互相引用，确认每张页面只复核一次。修改一行规则，看看旧草稿能否继续通过。

## 验证边界

引用关系由样本显式登记，本地文件提供规则正文。结果按离变更来源的最短距离分层，只列待复核页面。循环引用的内容要先一起核对，不能按层次直接重算并发布。
