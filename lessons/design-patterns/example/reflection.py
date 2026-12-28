class ReflectiveAgent:
    def __init__(self, llm, critic=None, max_self_correct=2):
        self.writer = llm
        self.reviewer = critic if critic is not None else llm
        self.limit = max_self_correct

    def run(self, task):
        draft = self.writer.chat([{"role": "user", "content": task}])
        history = []
        for attempt in range(self.limit + 1):
            if not isinstance(draft, str) or not draft.strip() or "<done>" in draft:
                return {"status": "invalid_draft", "history": history}
            if history and draft.strip() == history[-1]:
                return {"status": "unchanged", "history": history}
            history.append(draft.strip())
            request = [
                {"role": "system", "content": "按任务逐项复查。通过只回 <done>，否则列出问题。"},
                {"role": "user", "content": f"{task}\n草稿：{history[-1]}"},
            ]
            review = self.reviewer.chat(request)
            if not isinstance(review, str) or not review.strip():
                return {"status": "invalid_review", "history": history}
            if review.strip() == "<done>":
                return {"status": "reviewed", "answer": history[-1], "history": history}
            if attempt == self.limit:
                break
            draft = self.writer.chat([
                {"role": "user", "content": f"{task}\n原稿：{history[-1]}\n请按意见修订：{review}"}
            ])
        return {"status": "limit", "history": history}
