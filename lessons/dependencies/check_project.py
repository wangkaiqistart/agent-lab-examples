import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

with TemporaryDirectory() as folder:
    root = Path(folder)
    (root / "test_order.py").write_text(
        "import unittest\nfrom order import total\n"
        "class OrderTest(unittest.TestCase):\n"
        "    def test_total(self):\n"
        "        self.assertEqual(total(3, 4), 12)\n"
    )

    def verify(operator):
        (root / "order.py").write_text(f"def total(price, count): return price {operator} count\n")
        return subprocess.run([sys.executable, "-B", "-m", "unittest", "-v"],
                              cwd=root, text=True, capture_output=True, timeout=5)

    good, broken = verify("*"), verify("+")
    assert good.returncode == 0 and "test_total" in good.stderr
    assert broken.returncode != 0 and "FAIL: test_total" in broken.stderr
print("正确版本通过｜错误版本被 test_total 拦截")
