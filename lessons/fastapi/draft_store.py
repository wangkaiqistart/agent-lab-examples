import json
from pathlib import Path
from tempfile import TemporaryDirectory

class DraftStore:
    def __init__(self, path):
        self.path = path

    def apply(self, method, key, text=None):
        data = json.loads(self.path.read_text()) if self.path.exists() else {}
        if method not in {"GET", "POST", "PUT", "DELETE"}:
            return 405, None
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
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        temp.replace(self.path)
        return result

with TemporaryDirectory() as folder:
    path = Path(folder) / "drafts.json"
    assert DraftStore(path).apply("POST", "d1", "等待") == (201, "等待")
    store = DraftStore(path)
    assert store.apply("POST", "d1", "其他")[0] == 409
    assert store.apply("GET", "d1") == (200, "等待")
    assert store.apply("PUT", "d1", "完成") == (200, "完成")
    assert store.apply("DELETE", "d1") == (204, None)
    assert DraftStore(path).apply("GET", "d1")[0] == 404
print("创建 201｜重读 200｜冲突 409｜删除后 404")
