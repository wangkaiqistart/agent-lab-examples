def call_llm_with_fallback(invoke, messages, events):
    for model in ("primary", "primary", "backup"):
        events.append(("start", model))
        try:
            return invoke(model, messages)
        except TimeoutError as error:
            if model == "backup":
                raise RuntimeError("所有模型超时") from error
        finally:
            events.append(("close", model))

backup_timeout = TimeoutError("backup")

def fake(model, messages):
    if not messages:
        raise ValueError("消息不足")
    if model == "primary":
        raise TimeoutError(model)
    if messages == ["slow"]:
        raise backup_timeout
    return "ok"

events = []
answer = call_llm_with_fallback(fake, ["hi"], events)
assert answer == "ok"
attempts = [model for action, model in events if action == "start"]
assert attempts == ["primary", "primary", "backup"]
assert events == [(action, model) for model in attempts for action in ("start", "close")]
for messages, error_type, count in [([], ValueError, 1), (["slow"], RuntimeError, 3)]:
    trace = []
    try:
        call_llm_with_fallback(fake, messages, trace)
    except error_type as exc:
        if error_type is RuntimeError:
            assert exc.__cause__ is backup_timeout
    else:
        raise AssertionError("异常被吞掉")
    assert trace == [(action, model) for model in attempts[:count]
                     for action in ("start", "close")]
print(" → ".join(attempts), end="｜参数错误只尝试一次\n")
