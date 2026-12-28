import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

test = TestCase()

def unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("报告字段重复")
    return result

def export(base, name):
    if name != "reports/result.json":
        return None
    f = base / name
    if f.parent.is_symlink() or f.is_symlink() or not f.is_file():
        return None
    with f.open("rb") as stream:
        data = stream.read(1025)
    if len(data) > 1024:
        return None
    try:
        value = json.loads(data, object_pairs_hook=unique_fields)
    except (ValueError, UnicodeError):
        return None
    fields = ("passed", "failed")
    if not isinstance(value, dict) or not all(
        type(value.get(k)) is int and value[k] >= 0 for k in fields
    ):
        return None
    return {k: value[k] for k in fields}

with TemporaryDirectory() as path:
    base = Path(path)
    name = "reports/result.json"
    report = base / name
    report.parent.mkdir()
    (base / "input").write_text("input")
    report.symlink_to(base / "input")
    test.assertIsNone(export(base, name))
    test.assertIsNone(export(base, "input"))
    report.unlink()
    for invalid in (" " * 1025, '{"passed":true,"failed":0}',
                    '{"passed":6,"failed":2,"failed":0}'):
        report.write_text(invalid)
        test.assertIsNone(export(base, name))
    report.write_text('{"passed":4,"failed":0,"extra":"ignore"}')
    test.assertEqual(export(base, name), {"passed": 4, "failed": 0})
    failed = '{"passed":0,"failed":1}'.ljust(1024)
    report.write_text(failed, encoding="utf-8")
    counts = export(base, name)
    test.assertEqual(counts, {"passed": 0, "failed": 1})
    print("统计已导出，失败", counts["failed"], "项")
test.assertFalse(base.exists())
print("导出 2 份，拒绝 5 份，临时目录已回收")
