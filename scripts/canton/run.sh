#!/usr/bin/env bash
# Runs the Canton test from zero on Linux. Needs Java 21, Python 3 and about 3 GB of space.
# Usage: scripts/canton/run.sh OUTPUT_FILE
set -euo pipefail
V=3.7.7; HERE=$(cd "$(dirname "$0")" && pwd); OUT=$(realpath -m "${1:-canton-result.json}"); W=${WORK:-$(mktemp -d)}; cd "$W"
export DPM_HOME=$W/dpm PATH=$W/dpm/bin:$PATH TERM=${TERM:-xterm}
[ -x "$W/dpm/bin/dpm" ] || { curl -sSL https://get.digitalasset.com/install/install.sh -o install.sh; sh install.sh $V > install.log 2>&1; }
[ -d canton ] || { curl -sSL -o canton.tgz "https://github.com/digital-asset/canton/releases/download/v$V/canton-open-source-$V.tar.gz"; mkdir canton; tar xzf canton.tgz -C canton --strip-components=1; }
rm -rf project ready; mkdir project; cp -r "$HERE/daml" "$HERE/daml.yaml" project/; (cd project && dpm build)
export DAR=$(find "$W/project" -name '*.dar' | head -1) READY=$W/ready
# Canton asks for a fixed protocol version when it sees CI set. Without it, it picks its default, as in the published runs.
env -u CI canton/bin/canton daemon -c "$HERE/network.conf" --bootstrap "$HERE/start.canton" > console.log 2>&1 & PID=$!; trap 'kill $PID 2>/dev/null || true' EXIT
for i in $(seq 1 120); do [ -f "$READY" ] && break; kill -0 $PID || { tail -40 console.log; exit 1; }; sleep 2; done
python3 -B "$HERE/run.py" "$OUT"
