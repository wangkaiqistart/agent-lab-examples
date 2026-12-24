#!/usr/bin/env bash
# 同一条管道，比较开启 pipefail 前后的退出状态。
set +o pipefail
bash -c 'printf "一行\n"; exit 7' | wc -l
echo "$?"
set -o pipefail
bash -c 'printf "一行\n"; exit 7' | wc -l
echo "$?"
