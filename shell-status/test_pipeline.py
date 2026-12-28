import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from pipeline import ROOT, run_check


class Pipe(unittest.TestCase):
    def test_failed(self):
        """日志成功写入后，失败的检查会被误报为通过吗？

        在带空格的临时路径运行失败样本。
        检查退出码为 1，日志中有 failed，标准输出没有“检查通过”。
        三个条件分别覆盖状态、留证与提示。
        """
        with TemporaryDirectory(prefix="case with spaces ") as path:
            result = run_check(Path(path), passing=False)
            self.assertEqual(result.returncode, 1)
            self.assertIn("failed", (Path(path) / "test.log").read_text())
            self.assertNotIn("检查通过", result.stdout)

    def test_passed(self):
        with TemporaryDirectory(prefix="passing ") as path:
            result = run_check(Path(path), passing=True)
            self.assertEqual(result.returncode, 0)
            self.assertIn("检查通过", result.stdout)

    def test_pair(self):
        run = subprocess.run(
            ["bash", str(ROOT / "pipe.sh")], text=True, capture_output=True, check=True
        )
        self.assertEqual(run.stdout.split(), ["1", "0", "1", "7"])

    def test_rerun_after_fix(self):
        with TemporaryDirectory(prefix="project with spaces ") as path:
            folder = Path(path)
            log = folder / "test.log"
            self.assertEqual(run_check(folder, passing=False).returncode, 1)
            self.assertIn("failed", log.read_text())
            result = run_check(folder, passing=True)
            self.assertEqual(result.returncode, 0)
            self.assertIn("检查通过", result.stdout)
            self.assertIn("1 passed", log.read_text())
            self.assertNotIn("failed", log.read_text())
