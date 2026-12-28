def validate(data):
    if not isinstance(data, dict) or set(data) != {"name", "model", "limits"}:
        raise ValueError("request")
    for key in ("name", "model"):
        if not isinstance(data[key], str) or not data[key].strip():
            raise ValueError(key)
    limits = data["limits"]
    if not isinstance(limits, dict) or set(limits) != {"max_tokens"}:
        raise ValueError("limits")
    amount = limits["max_tokens"]
    if type(amount) is not int or not 1 <= amount <= 4096:
        raise ValueError("limits.max_tokens")
    return data["name"].strip(), data["model"].strip(), amount

good = {"name": " 调度 ", "model": "small", "limits": {"max_tokens": 64}}
assert validate(good) == ("调度", "small", 64)
errors = []
for variant in [dict(good, admin=True), {"model": "small", "name": "调度"},
                dict(good, limits={"max_tokens": 0}), dict(good, limits={"max_tokens": True})]:
    try:
        validate(variant)
    except ValueError as exc:
        errors.append(str(exc))
assert errors == ["request", "request", "limits.max_tokens", "limits.max_tokens"]
print(f"合法请求 1｜拒绝 {len(errors)}｜错误路径 {errors[-1]}")
