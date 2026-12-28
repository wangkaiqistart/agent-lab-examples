records = [
    ("session", ("u1", "A", "s1"), 5, "trace-1", "已定位失败"),
    ("user", "u1", 20, "preference", "中文回答"),
    ("project", "A", 10, "README@v2", "python -m unittest"),
]
def recall(user, project, session, now, allowed):
    if not isinstance(allowed, (set, frozenset)) or project not in allowed:
        return []
    keys = {"session": (user, project, session), "user": user, "project": project}
    return [text for kind, key, expires, source, text in records
            if key == keys[kind] and now < expires and isinstance(source, str) and source.strip()]

records.append(("user", "u1", 30, "  ", "未经核实的偏好"))
assert len(recall("u1", "A", "s1", 1, {"A"})) == 3
assert len(recall("u1", "A", "s1", 5, {"A"})) == 2
assert len(recall("u1", "A", "s2", 1, {"A"})) == 2
assert recall("u2", "A", "s1", 1, {"A"}) == ["python -m unittest"]
assert recall("u1", "B", "s1", 1, {"B"}) == ["中文回答"]
assert recall("u1", "A", "s1", 20, {"A"}) == []
assert not recall("u2", "A", "s2", 1, {"B"})
for invalid in ("AB", None, ["A"], {"A": False}):
    assert not recall("u1", "A", "s1", 1, invalid)
assert len(recall("u1", "A", "s1", 1, frozenset({"A"}))) == 3
print("新会话 2 条｜切换项目 1 条｜过期 0 条")
