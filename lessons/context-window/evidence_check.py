truth = ["在途", None, "已签收", None, "已下单"]
before = ["在途", "已装车", "已签收", "已发货", "已下单"]
after = ["在途", "未知", "已签收", "未知", "已下单"]

allowed = {"在途", "已装车", "已签收", "已发货", "已下单", "未知"}

def evaluate(answers):
    fabricated = correct = 0
    for fact, answer in zip(truth, answers, strict=True):
        # 只有明确回答“未知”才算拒答。
        if not isinstance(answer, str) or answer not in allowed:
            raise ValueError("回答缺失或状态无效")
        if answer == "未知":
            correct += fact is None
        elif answer == fact:
            correct += 1
        else:
            fabricated += 1
    return fabricated, correct

a, b = evaluate(before), evaluate(after)
assert a == (2, 3) and b == (0, 5)
abstain = evaluate(["未知"] * 5)
assert abstain == (0, 2)
# 第一笔明明还在运输途中，答“已签收”同样没有依据。
contradiction = evaluate(["已签收", *after[1:]])
assert contradiction == (1, 4)
for bad in (truth, after[:-1], after + ["未知"], [""] * 5, ["发货中"] * 5):
    try:
        evaluate(bad)
    except ValueError:
        continue
    raise AssertionError("漏答或无效回答不应参与评分")
print(f"无依据回答 {a[0]} → {b[0]}｜完整答对 {b[1]}/5")
