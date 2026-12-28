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

scratch="$(mktemp -d)"
trap 'rm -r -- "$scratch"' EXIT
cd "$scratch"
create_python_project orders
[[ -f orders/README.md && -d orders/tests && -d orders/src ]]
[[ $(find orders -mindepth 1 | wc -l) -eq 3 ]]
if create_python_project orders 2>/dev/null; then exit 1; fi
if create_python_project 2>/dev/null; then exit 1; fi
if create_python_project ../other 2>/dev/null; then exit 1; fi
printf '创建成功｜重名、缺参和越界路径被拒绝\n'
