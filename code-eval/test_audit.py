from unittest import TestCase

from audit import Finding, accept, scan


class AuditTests(TestCase):
    files = {"a.py": 'text="TODO: 文字"\n# TODO: 写测试\n', "b.md": "# TODO: 说明"}

    def test_only_comment(self):
        self.assertEqual(list(scan(self.files)), [Finding("a.py", 2, "# TODO: 写测试")])

    def test_same_count_wrong_quote(self):
        """报告里的文件、行号和条数都对，原文错了也能交付吗？

        替换同一行的 TODO 文本。
        验收应失败，缺失和额外记录各有一条。
        只对比总数会让两个方向的差异相互抵消。
        """
        row = accept(self.files, [Finding("a.py", 2, "# TODO: 加标签")])
        self.assertFalse(row["accepted"])
        self.assertEqual((len(row["missing"]), len(row["extra"])), (1, 1))

    def test_changed_snapshot(self):
        report = list(scan(self.files))
        self.assertTrue(accept(self.files, report)["accepted"])
        self.assertFalse(accept({**self.files, "c.py": "# TODO: 修订"}, report)["accepted"])
        self.assertEqual(accept(self.files, report * 2)["duplicates"], 1)

    def test_tokenization_errors_are_not_empty_files(self):
        files = {
            **self.files,
            "broken.py": "# TODO: 不完整\nresult = (",
            "quote.py": 'text = "缺少结束引号',
        }
        result = accept(files, list(scan(self.files)))
        self.assertFalse(result["accepted"])
        self.assertEqual(result["unscanned"], ["broken.py", "quote.py"])
        self.assertEqual(result["missing"], [])
        self.assertEqual(result["extra"], [])

    def test_empty(self):
        self.assertTrue(accept({}, [])["accepted"])


class ExpiryChecks(TestCase):
    def test_runtime_boundary(self):
        from expiry import failures, new, old

        self.assertEqual(failures(old), [20])
        self.assertEqual(failures(new), [])
