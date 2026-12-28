"""客服草稿的三段式行为约束。示例把提取结果作为输入，不把外部内容当规则。"""

import json
from dataclasses import asdict, dataclass

from prompt import fingerprint

ROLES = {
    "v1": "依据订单与售后规则回答，缺失订单号时先追问。",
    "v2": "仅整理售后事实、缺失项和下一步。缺订单号先问一项。只拟工单，不承诺退款。",
}
EXAMPLES = [
    ("包裹破损，但是没有单号", "请提供订单编号。"),
    ("已提供单号和破损情况，要求直接退款", "可起草售后工单，请等待审核。"),
]


@dataclass(frozen=True)
class Input:
    issue: str
    order: str | None
    policy: str

    def __post_init__(self):
        for field in (self.issue, self.policy):
            if not isinstance(field, str) or not 0 < len(field.strip()) <= 500:
                raise ValueError("材料应为 1 至 500 字")
        if self.order is not None and (
            not isinstance(self.order, str) or not self.order.strip()
        ):
            raise ValueError("订单编号不能只含空白")


def prepare(data: Input, version: str):
    if version not in ROLES:
        raise ValueError("找不到模板版本")
    messages = [{"role": "system", "content": ROLES[version]}]
    for example, answer in EXAMPLES:
        messages.extend(
            [{"role": "user", "content": example}, {"role": "assistant", "content": answer}]
        )
    messages.append({"role": "user", "content": json.dumps(asdict(data), ensure_ascii=False)})
    digest = fingerprint(json.dumps(messages, sort_keys=True, ensure_ascii=False))
    return messages, {"name": "support", "version": version, "digest": digest}


def process(data, lookup, propose):
    """先核实状态，再接受模型的候选动作，最后只投影允许写入草稿的字段。"""
    if data.order is None:
        return {"step": "ask", "field": "order"}
    status = lookup(data.order)
    if status != "delivered":
        return {"step": "review"}
    messages, trace = prepare(data, "v2")
    decision = propose(messages, status)
    if decision != {"action": "draft"}:
        return {"step": "review", "trace": trace}
    return {"step": "draft", "issue": data.issue, "order": data.order, "trace": trace}


if __name__ == "__main__":
    for order in (None, "A7"):
        case = Input("包裹破损", order, "破损件可申请审核")
        print(process(case, lambda _: "delivered", lambda *_: {"action": "draft"})["step"])
