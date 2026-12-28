import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

test = TestCase()

def recall(item, project, files, now):
    if item["project"] != project:
        return "不可见"
    if now >= item["expires"] or files.get(item["source"]) != item["snapshot"]:
        return "重新核对"
    return item["claim"]

def reopen(root):
    item = json.loads((root / "note.json").read_text(encoding="utf-8"))
    files = {p.relative_to(root).as_posix(): p.read_text(encoding="utf-8")
             for p in (root / "app").glob("*.py")}
    print(recall(item, "login_demo", files, 9))

def exercise(root):
    source = root / "app/session.py"
    source.parent.mkdir(parents=True)
    source.write_text("def valid(now, end): return now < end\n", encoding="utf-8")
    item = dict(project="login_demo", source="app/session.py", expires=10,
                snapshot=source.read_text(encoding="utf-8"), claim="到期时拒绝访问")
    (root / "note.json").write_text(json.dumps(item), encoding="utf-8")

    def read_again():
        output = subprocess.check_output([sys.executable, __file__, str(root)], text=True)
        return output.strip()

    found = read_again()
    test.assertEqual(found, item["claim"])
    source.rename(source.with_name("auth.py"))
    moved = read_again()
    test.assertEqual(moved, "重新核对")
    print(f"新会话读到 {found}，文件改名后 {moved}")

    files = {item["source"]: item["snapshot"]}
    test.assertEqual(recall(item, "payments", files, 9), "不可见")
    test.assertEqual(recall(item, "login_demo", files, 10), "重新核对")
    for changed in ({}, {"app/session.py": "now <= end"}):
        test.assertEqual(recall(item, "login_demo", changed, 9), "重新核对")
    print("只复用同项目且来源有效的记忆")

if __name__ == "__main__":
    if len(sys.argv) == 2:
        reopen(Path(sys.argv[1]))
    else:
        with TemporaryDirectory() as tmp:
            exercise(Path(tmp) / "login_demo")
