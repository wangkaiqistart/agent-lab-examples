truth = ["在途", None, "已签收", None, "已下单"]
before = ["在途", "已装车", "已签收", "已发货", "已下单"]
after = ["在途", "未知", "已签收", "未知", "已下单"]

def evaluate(answers):
    fabricated = correct = 0
    for fact, answer in zip(truth, answers, strict=True):
        if answer == "未知":
            correct += fact is None
        elif answer == fact:
            correct += 1
        else:
            fabricated += 1
    return fabricated, correct

a, b = evaluate(before), evaluate(after)
assert a == (2, 3) and b == (0, 5)
assert evaluate(["未知"] * 5) == (0, 2)
print(f"无依据回答 {a[0]} → {b[0]}｜完整答对 {b[1]}/5")
