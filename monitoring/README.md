# 错误率超过阈值，为何到下一分钟仍未告警？

分开统计业务终态、模型取消、工具失败与检索命中。重放八次窗口评估，检查样本下限和持续时间。

[独立实现提示词](prompt.txt) · [在线读源码](https://agent.wwkq.top/research/monitoring/)

相关笔记　[Agent 监控与告警](https://agent.wwkq.top/kb/lesson/monitoring/)

## 复现

熟悉成功率和时间窗口即可。计算比率前，先确定取消和失败分别进入哪个分母。

进入本目录，使用 Python 3.12 的独立环境。只需标准库。

```sh
python metrics.py
python -m unittest discover -v
```

## 从代码里找证据

### 为每个指标选择分母

[`metrics.py · aggregate`](metrics.py)　业务请求中 success、human 和 unknown 各一条，成功与接管均为 1/3。模型耗时和失败率只统计 success 和 error，取消单列。没有分母时返回 (0, 0)，看板应标为“暂无样本”。

### 只有持续异常才报警

[`metrics.py · alerts`](metrics.py)　样本不足、低于或等于阈值、采样不连续都会重置计时。按评估时间计算持续时长。

### 缺失不插值

[`test_metrics.py · test_gaps`](test_metrics.py)　让中间一分钟消失，后续高失败率必须重新累计，不能把未知时间算作持续异常。

## 如何核对结果

演示的标准输出如下。上面的测试命令在本目录共收集 9 项，关键用例见 [`test_metrics.py`](test_metrics.py)。

```text
全样本统计 {'成功': (1, 3), '接管': (1, 3), '未知': 1, '模型失败': (1, 2), '模型耗时': (4, 2), '取消': 1, '选择正确': (1, 1), '工具失败': (1, 2), '检索命中': (1, 2)}
[(0, 'small'), (1, 'pending'), (2, 'clear'), (3, 'pending'), (4, 'pending'), (5, 'pending'), (6, 'firing'), (7, 'clear')]
```

## 关键测试

**中间少一次评估，能用前后两段异常拼出连续告警吗？**

让第 3 次评估缺失，输入时刻为 1、2、4、5、6、7。检查所有 firing 时刻，只有 7 应触发，避免把缺测误算成连续异常。

[查看断言 · `Metrics.test_gaps`](test_metrics.py#L14)。在当前目录单独运行这项测试。

```sh
python -m unittest -v test_metrics.Metrics.test_gaps
```

## 换一个条件

把某次窗口改成恰好百分之十，再删掉一个采样点。观察持续时间是否被重置，取消请求是否改变模型失败率。

## 验证边界

用 Python 计算合成事件，窗口计数已预聚合。附带 PromQL 查询供阅读，没有启动指标采集器或发送通知。
