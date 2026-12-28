import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


class Scaffold(unittest.TestCase):
    def test_path_and_rerun(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "有 空格"
            for attempt in range(2):
                subprocess.run(
                    ["bash", "scaffold.sh", str(path)], check=True, capture_output=True
                )
                page = path / "README.md"
                if attempt == 0:
                    page.write_text("手写笔记", encoding="utf-8")
                self.assertEqual(page.read_text(encoding="utf-8"), "手写笔记")
                self.assertTrue((path / "tests" / "__init__.py").is_file())

    def test_missing_arg(self):
        self.assertNotEqual(
            subprocess.run(["bash", "scaffold.sh"], capture_output=True).returncode, 0
        )
