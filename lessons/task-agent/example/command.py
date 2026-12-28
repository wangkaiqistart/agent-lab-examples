import re


def read_text(response):
    choice = response.choices[0] if response.choices else None
    if (not choice or choice.finish_reason != "stop" or getattr(choice.message, "refusal", None)
            or getattr(choice.message, "tool_calls", None)
            or getattr(choice.message, "function_call", None) is not None):
        raise ValueError("模型回复未正常结束")
    text = choice.message.content
    if not isinstance(text, str) or not text.strip():
        raise ValueError("模型回复为空")
    return text.strip()


def parse(text):
    # 练习约定参数是非空纯文本。严格匹配整条回复，避免混合两种指令。
    done = re.fullmatch(r"<done>([^<>]+)</done>", text)
    if done and done[1].strip():
        return "done", done[1].strip()
    call = re.fullmatch(r"<tool>(\w+)</tool>\s*<params>([^<>]+)</params>", text)
    if not call or not call[2].strip() or call[1] == "done":
        raise ValueError("缺少工具名或参数，或指令不完整")
    return call[1], call[2].strip()
