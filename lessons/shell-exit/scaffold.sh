#!/usr/bin/env bash
set -euo pipefail

create_python_project() {
  if [[ $# != 1 || ! $1 =~ ^[a-z][a-z0-9_]*$ ]]; then
    printf '用法 create_python_project 项目名\n' >&2
    return 2
  fi
  local project="$1"
  mkdir "$project" || return 3
  mkdir "$project/src" "$project/tests" || return 4
  printf '# %s\n' "$project" > "$project/README.md"
}

expect_error() {
  local expected="$1" actual=0
  shift
  create_python_project "$@" 2>/dev/null || actual=$?
  if [[ $actual != "$expected" ]]; then
    printf '预期退出码 %s，实际 %s\n' "$expected" "$actual" >&2
    exit 1
  fi
}

export LC_ALL=C
scratch="$(mktemp -d)"
trap 'rm -r -- "$scratch"' EXIT
mkdir "$scratch/work"
cd "$scratch/work"
create_python_project orders
[[ -d orders/src && -d orders/tests ]] || { printf '缺少目录\n' >&2; exit 1; }
[[ $(cat orders/README.md) == '# orders' ]] || { printf '说明文件内容错误\n' >&2; exit 1; }
printf '保留我的修改\n' > orders/README.md
expect_error 3 orders
expect_error 2
expect_error 2 ''
expect_error 2 a b
expect_error 2 ../other
[[ $(cat orders/README.md) == '保留我的修改' && ! -e ../other ]] || { printf '原文件或父目录被改动\n' >&2; exit 1; }
[[ $(find orders -mindepth 1 | wc -l) -eq 3 ]] || { printf '项目产物数量错误\n' >&2; exit 1; }
[[ $(find . -mindepth 1 -maxdepth 1 | wc -l) -eq 1 ]] || { printf '出现多余项目\n' >&2; exit 1; }
printf '创建成功｜重名、缺参和越界路径被拒绝\n'
