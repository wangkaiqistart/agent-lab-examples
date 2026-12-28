from unittest import TestCase

test = TestCase()

def retrieve(question, pages, *, resolved=True, ticket_type_required=False, ticket_type=""):
    question = question.strip() if isinstance(question, str) else ""
    ticket_type = ticket_type.strip() if isinstance(ticket_type, str) else ""
    if resolved is not True or not question or (ticket_type_required and not ticket_type):
        return "追问", 0
    if ticket_type_required:
        question = ticket_type.strip() + " " + question
    answers = set()
    for turn, query in enumerate([question, question + " 当前规则"], 1):
        # 同一适用范围内的冲突不能因为其中一条排名低就被忽略。
        usable = [
            (answer.strip(), score) for answer, score, valid in pages.get(query, [])
            if valid is True and type(score) in (float, int) and 0 <= score <= 1
            and isinstance(answer, str) and answer.strip()
        ]
        answers.update(answer for answer, _ in usable)
        if len(answers) > 1:
            return "复核", turn
        for answer, score in usable:
            if score >= 0.7:
                return answer, turn
    return "证据不足", 2

q = "折扣"
test.assertEqual(retrieve(q, {q: [("10%", 0.4, True)],
                    q + " 当前规则": [("10%", 0.9, True)]}), ("10%", 2))
for valid, expected in [(True, "复核"), (False, "1 件")]:
    evidence = {"普通票 行李": [("2 件", 0.4, valid)],
                "普通票 行李 当前规则": [("1 件", 0.9, True)]}
    test.assertEqual(retrieve("行李", evidence, ticket_type_required=True,
                    ticket_type="普通票"), (expected, 2))
test.assertEqual(retrieve(q, {}), ("证据不足", 2))
test.assertEqual(retrieve("  ", {}), ("追问", 0))
test.assertEqual(retrieve("那改过以后呢？", {}, resolved=False), ("追问", 0))
test.assertEqual(retrieve(q, {}, ticket_type_required=True), ("追问", 0))
test.assertEqual(retrieve(q, {"儿童票 折扣": [("半价", 1, True)]},
                ticket_type_required=True, ticket_type="儿童票"), ("半价", 1))
for invalid in ["false", False, 1, None]:
    test.assertEqual(retrieve(q, {q: [("15%", 1, invalid)]}), ("证据不足", 2))
test.assertEqual(retrieve(q, {q: [("10%", 0.7, True)]}), ("10%", 1))
test.assertEqual(retrieve(q, {q: [("10%", 0.9, True), ("15%", 0.4, True)]}), ("复核", 1))
test.assertEqual(retrieve(q, {q: [("10%", 1, True), ("15%", 1, True)]}), ("复核", 1))
print("重查后命中｜无资料和过期均停止｜歧义追问｜冲突复核")
