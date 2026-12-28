tokens = "收到 付款 咨询 先 核实".split()
next_token = [(tokens[:i], tokens[i]) for i in range(1, len(tokens))]
question = "付款了，订单却未更新，怎么办？"
demo = {"instruction": question, "answer": "先核实付款状态"}
choices = ["退款已完成", "先核实付款状态"]
rewards = [-1, 1]
ranked = sorted(zip(rewards, choices, strict=True), reverse=True)
assert all(context + [label] == tokens[:len(context) + 1] for context, label in next_token)
assert ranked[0][1] == demo["answer"] and ranked[0][0] > ranked[1][0]
print(f"预测目标 {next_token[-1][1]}｜示范 1 条｜首选 {ranked[0][1]}")
