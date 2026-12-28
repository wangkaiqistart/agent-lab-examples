from types import SimpleNamespace
from unittest.mock import MagicMock
from llm_client import LLMClient, ReplyError

llm = LLMClient("offline", "https://example.invalid", "local")
llm.client = MagicMock()
llm.client.chat.completions.create.return_value = SimpleNamespace(
    choices=[SimpleNamespace(finish_reason="stop", message=SimpleNamespace(content="ok"))],
    model="local", usage=None,
)
answer = llm.chat("问题")
assert answer.total_tokens is None and answer.content == "ok"
assert llm.client.chat.completions.create.call_count == 1
def choice(reason, content, **extras):
    msg = SimpleNamespace(content=content, **extras)
    return [SimpleNamespace(finish_reason=reason, message=msg)]

for choices, expected in [
    ([], "empty_choices"),
    (choice("length", "半句"), "truncated"),
    (choice(None, "未结束"), "incomplete"),
    (choice("stop", " "), "empty_text"),
    (choice("stop", "正文", refusal="拒绝"), "refusal"),
    (choice("tool_calls", None, tool_calls=[{}]), "tool_request"),
]:
    llm.client.chat.completions.create.return_value.choices = choices
    for call in [lambda: llm.chat("问题"), lambda: llm.chat_with_history([])]:
        try:
            call()
        except ReplyError as exc:
            assert exc.kind == expected
            if choices:
                assert exc.finish_reason == choices[0].finish_reason
        else:
            raise AssertionError("错误回执进入了正常分支")
print("用量未知，保留回答")
