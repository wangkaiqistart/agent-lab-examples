#!/usr/bin/env bash
set -eu -o pipefail
cd "${1:?请传入项目目录}"
python -m pytest -q 2>&1 | tee test.log
printf '检查通过\n'
