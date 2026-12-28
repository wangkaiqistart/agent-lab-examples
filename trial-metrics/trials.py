"""同题、同条件、独立重置后得到的样本。未知结果不从分母删除。"""

from fractions import Fraction
from math import comb


def release_gate(source, checked, delivered, passed, review):
    """协议自测不计为模型成绩。
    程序检查失败时拒绝，版本不一致或评分缺失时等待证据。"""
    if source != "trial":
        return "excluded"
    if passed is False or review == "fail":
        return "reject"
    if not all(isinstance(v, str) and v.strip() for v in (checked, delivered)):
        return "pending"
    if checked != delivered or passed is not True or review != "pass":
        return "pending"
    return "accept"


def summarize(labels, k):
    """从全部组合中扣除全失败组合，得到至少一次成功。
    全成功单独计算，分母是同一批组合。"""
    n = len(labels)
    if type(k) is not int or not 1 <= k <= n:
        raise ValueError("抽样数量越界")
    if not set(labels) <= {"pass", "fail", "unknown"}:
        raise ValueError("无法识别的标签")
    passed = labels.count("pass")
    result = {"observed": Fraction(passed, n), "any": None, "all": None}
    if "unknown" in labels:
        return result
    # 至少一次通过的反面是 k 次全部失败。Fraction 保留确切比例以便和穷举对照。
    total = comb(n, k)
    result["any"] = Fraction(total - comb(n - passed, k), total)
    result["all"] = Fraction(comb(passed, k), total)
    return result


if __name__ == "__main__":
    for last in ["fail", "unknown"]:
        labels = ["pass"] * 3 + [last]
        stats = summarize(labels, 2)
        print(
            f"通过 {labels.count('pass')} / 总数 {len(labels)}，未知 {labels.count('unknown')}",
            *(f"{key}={value}" for key, value in stats.items()),
        )
    print("协议自测", release_gate("protocol_test", "a", "a", True, "pass"))
    print("交付后又改过", release_gate("trial", "a", "b", True, "pass"))
