from unittest import TestCase

from audit import Finding, accept, scan


class AuditTests(TestCase):
    files = {"a.py": 'text="TODO: 文字"\n# TODO: 写测试\n', "b.md": "# TODO: 说明"}

    def test_only_comment(self):
        self.assertEqual(list(scan(self.files)), [Finding("a.py", 2, "# TODO: 写测试")])

    def test_same_count_wrong_quote(self):
        row = accept(self.files, [Finding("a.py", 2, "# TODO: 加标签")])
        self.assertFalse(row["accepted"])
        self.assertEqual((len(row["missing"]), len(row["extra"])), (1, 1))

    def test_changed_snapshot(self):
        report = list(scan(self.files))
        self.assertTrue(accept(self.files, report)["accepted"])
        self.assertFalse(accept({**self.files, "c.py": "# TODO: 修订"}, report)["accepted"])
        self.assertEqual(accept(self.files, report * 2)["duplicates"], 1)

    def test_empty(self):
        self.assertTrue(accept({}, [])["accepted"])


class ExpiryChecks(TestCase):
    def test_runtime_boundary(self):
        from expiry import failures, new, old

        self.assertEqual(failures(old), [20])
        self.assertEqual(failures(new), [])
