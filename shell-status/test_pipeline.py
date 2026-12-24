import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from pipeline import ROOT, run_check


class Pipe(unittest.TestCase):
    def test_failed(self):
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
