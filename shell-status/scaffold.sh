#!/usr/bin/env bash
# 在调用者给定的位置准备项目骨架。重复运行时保留已有文件。
set -euo pipefail
root=${1:?用法: bash scaffold.sh 项目目录}
mkdir -p -- "$root"/{app,tests,docs}
for file in app/__init__.py tests/__init__.py README.md; do
    target="$root/$file"
    if [[ ! -e "$target" && ! -L "$target" ]]; then
        ( set -C; : > "$target" )
    fi
done
printf '已准备 %s\n' "$root"
