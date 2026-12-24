#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
if [ ! -f .local-pass ]; then
  python3 - <<'PY'
import secrets
with open(".local-pass", "x") as output:
    output.write(secrets.token_hex(24))
PY
fi
DRAFT_DB_PASSWORD=$(cat .local-pass)
export DRAFT_DB_PASSWORD
exec docker compose --env-file /dev/null "$@"
