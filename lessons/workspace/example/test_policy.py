from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock


def write(root, name, data, allow):
    # 仅用于独立样本，判断函数只接受一个固定文件名。
    if not allow(name):
        raise PermissionError(name)
    target = root / name
    target.write_text(data, encoding="utf-8")
    return target.read_text(encoding="utf-8")


def request(url, choose, client):
    if choose(url) != "Allow":
        return "denied"
    return client("HEAD", url, timeout=5)


class PolicyTest(unittest.TestCase):
    def test_fixed_files(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "artifacts").mkdir()
            config = root / ".env.demo"
            config.write_bytes(b"DEMO_ONLY=original")
            allowed = "artifacts/ok.txt"
            def permit(name):
                return name == allowed
            self.assertEqual(write(root, allowed, "sandbox-ok", permit), "sandbox-ok")
            with self.assertRaises(PermissionError):
                write(root, ".env.demo", "DEMO_ONLY=changed", permit)
            self.assertEqual(config.read_bytes(), b"DEMO_ONLY=original")
        self.assertFalse(root.exists())

    def test_client(self):
        local = Mock(return_value="mocked")
        url = "https://example.com"
        self.assertEqual(request(url, lambda _: "Abort", local), "denied")
        local.assert_not_called()
        self.assertEqual(request(url, lambda _: "Allow", local), "mocked")
        local.assert_called_once_with("HEAD", url, timeout=5)
