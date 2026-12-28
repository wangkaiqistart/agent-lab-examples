"""交错运行同一组业务题，每次创建新目录保留 JSON 证据。"""

import json
from pathlib import Path
from tempfile import mkdtemp

from grader import check, decide
from trials import CASES, run_trial


def compare():
    out = Path(mkdtemp(prefix="reports-", dir="."))
    for i, case in enumerate(CASES):
        versions = ["v1", "v2"] if i % 2 == 0 else ["v2", "v1"]
        result = {}
        for version in versions:
            row = run_trial(case, version)
            status, reason = check(row)
            result[version] = status
            row["program"] = {"status": status, "reason": reason}
            row["decision"], row["why"] = decide(row)
            if status == "reject":
                row["hypothesis"] = (
                    "检查相同编号是否复用了原预占记录，以及是否校验商品和数量"
                )
                row["retest"] = "复跑相同请求、参数冲突和并发竞争，核对库存与有效记录"
            target = out / f"{case}-{version}.json"
            target.write_text(
                json.dumps(row, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        print(case, "v1", result["v1"], "→ v2", result["v2"])
    print("逐次证据", out.name, "｜报告语义尚待复核")
    return out


if __name__ == "__main__":
    compare()
