"""对同一个金额抽取任务，比较三种训练信号。演示数据构造，不做反向传播。"""

from numbers_demo import reward


def targets(sequence, start):
    """将答案起点以前的标签遮掉。start=1 时每个有前文的词都要预测。"""
    if not 1 <= start < len(sequence):
        raise ValueError("样本里必须有要预测的词")
    return [(sequence[:i], sequence[i]) for i in range(start, len(sequence))]


def judge(outputs, expected):
    """程序提供任务奖励，缺失或错误的金额不能凭格式得分。"""
    return [reward(item, expected)[1] for item in outputs]


if __name__ == "__main__":
    sample = ["发票", "金额", "十八元", "回答", "18"]
    print("全部预测", len(targets(sample, 1)), "仅回答", targets(sample, 4))
    print("评分", judge([{"amount": 80}, {"amount": 18}], 18))
