#!/usr/bin/env bash
set -euo pipefail
FILE="${1:-$HOME/langfuse/docker-compose.yml}"
[ -f "$FILE" ] || { echo "Not found: $FILE"; exit 1; }
[ -e "$FILE.bak" ] && { echo "$FILE.bak exists, so this has already run. Nothing changed."; exit 1; }
cp "$FILE" "$FILE.bak"

gen() { openssl rand -hex "$1"; }
PG=$(gen 16); SALT_V=$(gen 16); ENC=$(gen 32); CH=$(gen 16)
MINIO=$(gen 16); REDIS=$(gen 16); NEXT=$(gen 32)

sed -i \
  -e "s|postgres:postgres@postgres|postgres:${PG}@postgres|g" \
  -e "s|POSTGRES_PASSWORD:-postgres}|POSTGRES_PASSWORD:-${PG}}|g" \
  -e "s|SALT:-mysalt}|SALT:-${SALT_V}}|g" \
  -e "s|ENCRYPTION_KEY:-0\{64\}}|ENCRYPTION_KEY:-${ENC}}|g" \
  -e "s|CLICKHOUSE_PASSWORD:-clickhouse}|CLICKHOUSE_PASSWORD:-${CH}}|g" \
  -e "s|:-miniosecret}|:-${MINIO}}|g" \
  -e "s|:-myredissecret}|:-${REDIS}}|g" \
  -e "s|NEXTAUTH_SECRET:-mysecret}|NEXTAUTH_SECRET:-${NEXT}}|g" \
  "$FILE"

echo "Done. Original saved as $FILE.bak"
