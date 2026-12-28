from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
import json

class DraftStore:
    def __init__(self, path):
        self.path = path

    def apply(self, method, key, text=None):
        if method not in ("GET", "POST", "PUT", "DELETE"):
            return 405, None
        if not isinstance(key, str) or not key.strip():
            return 422, None
        data = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}
        if method == "POST" and key in data:
            return 409, None
        if method != "POST" and key not in data:
            return 404, None
        if method == "GET":
            return 200, data[key]
        if method == "DELETE":
            del data[key]
            result = 204, None
        else:
            if not isinstance(text, str) or not text.strip():
                return 422, None
            data[key] = text.strip()
            result = (201 if method == "POST" else 200), data[key]
        with NamedTemporaryFile(dir=self.path.parent, delete=False) as target:
            temp = Path(target.name)
        try:
            temp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            temp.replace(self.path)
        finally:
            temp.unlink(missing_ok=True)
        return result

def expect(actual, expected):
    if actual != expected:
        raise AssertionError((actual, expected))

with TemporaryDirectory() as folder:
    path = Path(folder) / "drafts.json"
    expect(DraftStore(path).apply("POST", "d1", "等待"), (201, "等待"))
    store = DraftStore(path)
    before = path.read_bytes()
    expect(store.apply("POST", "d1", "其他"), (409, None))
    expect(store.apply("PUT", "missing", " "), (404, None))
    expect(store.apply("PUT", "d1", " "), (422, None))
    expect(store.apply("PATCH", "d1", "新"), (405, None))
    assert path.read_bytes() == before and list(path.parent.iterdir()) == [path]
    expect(store.apply("GET", "d1"), (200, "等待"))
    expect(store.apply("PUT", "d1", " 完成 "), (200, "完成"))
    expect(DraftStore(path).apply("GET", "d1"), (200, "完成"))
    expect(store.apply("DELETE", "d1"), (204, None))
    expect(DraftStore(path).apply("GET", "d1")[0], 404)
    assert json.loads(path.read_text(encoding="utf-8")) == {}

    # JSON 对象的键只能是字符串，整数 1 会与字符串 "1" 冲突。
    expect(store.apply("POST", "1", "原文"), (201, "原文"))
    before = path.read_bytes()
    for key in (1, True, None, [], "", " "):
        expect(store.apply("PATCH", key), (405, None))
        for method in ("POST", "PUT", "GET", "DELETE"):
            expect(store.apply(method, key, "覆盖"), (422, None))
            assert path.read_bytes() == before
    expect(DraftStore(path).apply("GET", "1"), (200, "原文"))
print("创建 201｜重读 200｜冲突 409｜删除后 404")
