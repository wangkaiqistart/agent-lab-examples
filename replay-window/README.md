# 浏览器补到了最后一条事件，就代表没有漏消息吗？

让后台连续发布四条事件，窗口只保留两条。比较首次订阅、正常续读、游标淘汰和主动取消。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/replay-window/)

相关笔记　[DeerFlow 的研究流程与断线恢复](https://agent.wwkq.top/kb/topics/replay-window/)

## 复现

会按递增编号读事件即可。留意窗口里最早保存的编号和客户端上一次确认的位置。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python window.py
python -m unittest discover -v
```

## 从代码里找证据

### 限制只保留最近事件

[`window.py · publish`](window.py)　序号只增不减，哪怕最早的内容已被丢弃，仍然可以识别客户端落后了多少。

### 显式标记窗口缺口

[`window.py · resume`](window.py)　先核对线程和运行，再比对最早序号。上一条已淘汰不等于一定有缺口，要看下一条还在不在。

### 把断线和取消分开

[`window.py · disconnect`](window.py)　继续运行和取消需要明确的策略，结束后再次断开不会改写终态。

### 检验两个相邻边界

[`test_window.py · test_evicted_cursor`](test_window.py)　保存 B 时能从 C 完整接续，保存 A 时虽然也收到 C 和 D，却已经缺少 B。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 5 项，关键用例见 [`test_window.py`](test_window.py)。

```text
游标 3 (0, ['D'], 'running')
游标 4 (0, [], 'running')
游标 1 (1, ['C', 'D'], 'running')
游标 2 (0, ['C', 'D'], 'running')
游标 None (2, ['C', 'D'], 'running')
```

## 关键测试

**两个游标都收到 C、D，为什么只有一个需要补历史？**

从序号 1 续订会缺一条，从序号 2 续订没有缺口，从序号 4 续订收到空列表。必须同时核对缺口与返回内容。

[查看断言 · `Window.test_evicted_cursor`](test_window.py#L18)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_window.Window.test_evicted_cursor
```

## 换一个条件

游标为 1 时，本地已有 A，窗口只剩 C 和 D。直接拼接会漏掉 B。先从独立历史样本补回 B 再拼，核对结果为 ABCD。这里只报告缺口，没有内置全量快照。

## 验证边界

窗口只在内存中存在，序号从一开始且连续。这里模拟运行服务的语义，不代表任何特定框架、代理或多进程部署的默认行为。
