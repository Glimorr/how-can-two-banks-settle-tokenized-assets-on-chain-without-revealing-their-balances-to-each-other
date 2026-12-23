#!/bin/bash
# Two banks, two chains: runs the trade on Matter Labs' public atomic interop demo. Needs Docker, git and about 1 GB. Usage: run.sh OUTPUT.json [WORK_FOLDER]
set -e; COMMIT=c30c8d74cc4feb4fe0d655dba15fe0df1762dcfa; HERE=$(cd "$(dirname "$0")" && pwd); OUT=$(realpath -m "$1"); W=${2:-$(mktemp -d)}; P=glimor-connect-w4
if [ ! -d "$W/demo" ]; then
  git clone -q --filter=blob:none --no-checkout https://github.com/matter-labs/era-contracts.git "$W/src"; cd "$W/src"; git sparse-checkout set --no-cone '/docs/atomic-interop/'; git checkout -q $COMMIT
  cp -r docs/atomic-interop/docs-atomic-interop-demo "$W/demo"
fi
cp "$HERE/bank-view.ts" "$W/demo/scripts/"; cd "$W/demo"; mkdir -p "$W/out"; chmod 777 "$W/out"
docker compose -p $P down >/dev/null 2>&1 || true
docker compose -p $P up -d --wait >/dev/null 2>&1; echo "two new chains are running"
docker compose -p $P run --rm --no-deps -T -v "$W/out:/out" --entrypoint sh demo -c 'cp -R /src/package.json /src/package-lock.json /src/scripts /src/contracts /app/ && npm ci --silent --no-audit --no-fund && npm i --silent --no-save --no-audit --no-fund @openzeppelin/contracts@5.4.0 && npx tsx scripts/bank-view.ts'
cp "$W/out/connect.json" "$OUT"; docker compose -p $P down >/dev/null 2>&1; echo "chains removed"
