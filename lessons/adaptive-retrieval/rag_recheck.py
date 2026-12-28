def retrieve(question, pages, *, resolved=True, ticket_type_required=False, ticket_type=""):
    question = question.strip()
    if resolved is not True or not question or (ticket_type_required and not ticket_type.strip()):
        return "追问", 0
    if ticket_type_required:
        question = ticket_type.strip() + " " + question
    for turn, query in enumerate([question, question + " 当前规则"], 1):
        hits = [answer for answer, score, valid in pages.get(query, [])
                if valid is True and type(score) in (float, int) and 0.7 <= score <= 1
                and isinstance(answer, str) and answer.strip()]
        if len(set(hits)) > 1:
            return "复核", turn
        if hits:
            return hits[0], turn
    return "证据不足", 2

q = "折扣"
assert retrieve(q, {q: [("旧线索", 0.4, True)],
                    q + " 当前规则": [("10%", 0.9, True)]}) == ("10%", 2)
assert retrieve(q, {}) == ("证据不足", 2)
assert retrieve("  ", {}) == ("追问", 0)
assert retrieve("那改过以后呢？", {}, resolved=False) == ("追问", 0)
assert retrieve(q, {}, ticket_type_required=True) == ("追问", 0)
assert retrieve(q, {"儿童票 折扣": [("半价", 1, True)]},
                ticket_type_required=True, ticket_type="儿童票") == ("半价", 1)
for invalid in ["false", False, 1, None]:
    assert retrieve(q, {q: [("15%", 1, invalid)]}) == ("证据不足", 2)
assert retrieve(q, {q: [("15%", 1, False)]}) == ("证据不足", 2)
assert retrieve(q, {q: [("10%", 1, True), ("15%", 1, True)]}) == ("复核", 1)
print("重查后命中｜无资料和过期均停止｜歧义追问｜冲突复核")
