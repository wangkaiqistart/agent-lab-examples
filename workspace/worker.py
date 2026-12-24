"""教学用固定测试。成功的退出码与是否写出有效产物由两个判断决定。"""

import json
import sys
from pathlib import Path


def main(mode):
    """正常计算始终通过，报告是否写出由样本控制，用于定位不同失败阶段。"""
    if mode == "fail" or sum([12, 30]) != 42:
        return 1
    if mode != "skip":
        report = {"passed": True if mode == "ok" else "true"}
        Path("report.json").write_text(json.dumps(report), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
