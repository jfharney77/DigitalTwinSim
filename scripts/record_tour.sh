#!/usr/bin/env bash
# Record a twin's guided tour: the whole tour as WebM with captions on and
# narration off, and its signature step as a short looping animated WebP.
#
#   scripts/record_tour.sh DellPowerStore                 start the twin, record, stop it
#   scripts/record_tour.sh DellPowerStore --loop-only     only the signature loop (seconds, not minutes)
#   scripts/record_tour.sh DellPowerStore --verify        record the loop twice and require identical frames
#   BASE_URL=http://127.0.0.1:5175 scripts/record_tour.sh DellPowerStore   the twin is already running
#
# Output goes to media/<Twin>/ (generated, gitignored; scripts/build_site.sh
# publishes it with the site when it exists). Everything after the twin's name
# is passed to scripts/record_tour.mjs, which documents how the recording is
# made deterministic. A full tour takes roughly as long to record as to watch.
set -uo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
[ $# -ge 1 ] || { sed -n '2,13p' "$0"; exit 2; }
name="$1"; shift

field() { python3 -c "
import json,sys
for c in json.load(open(sys.argv[1]))['components']:
    if sys.argv[2] in (c['directory'], c['name']):
        print(c.get(sys.argv[3]) or ''); break
else: sys.exit(1)" "$REPO/components.json" "$name" "$1"; }
dir="$(field directory)" || { echo "$name: not in components.json"; exit 2; }
[ -f "$REPO/$dir/backend/app/tour.py" ] || { echo "$name has no guided tour (backend/app/tour.py)"; exit 2; }

if [ -n "${BASE_URL:-}" ]; then
  (cd "$REPO" && node scripts/record_tour.mjs "$dir" "$@"); exit $?
fi

bport="${RECORD_BACKEND_PORT:-$(field backendPort)}"; fport="${RECORD_FRONTEND_PORT:-$(field frontendPort)}"
busy() { (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null; }
for p in "$bport" "$fport"; do
  busy "$p" && { echo "port $p is in use; stop the twin, or pass BASE_URL to record the one that is running"; exit 2; }
done
logs="$REPO/e2e/artifacts/$dir"; mkdir -p "$logs"
kill_tree() { local k; for k in $(pgrep -P "$1" 2>/dev/null); do kill_tree "$k"; done; kill "$1" 2>/dev/null; }
bpid=""; fpid=""
cleanup() { [ -n "$fpid" ] && kill_tree "$fpid"; [ -n "$bpid" ] && kill_tree "$bpid"; wait 2>/dev/null; }
trap cleanup EXIT

( cd "$REPO/$dir/backend" && "$REPO/scripts/link_twinkit.sh" "$PWD/.venv" >/dev/null
  export PYTHONPATH="$REPO${PYTHONPATH:+:$PYTHONPATH}"
  exec .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port "$bport" ) >"$logs/record-backend.log" 2>&1 &
bpid=$!
( cd "$REPO/$dir/frontend" && API_TARGET="http://127.0.0.1:$bport" exec npx vite --port "$fport" --strictPort --host 127.0.0.1 ) \
  >"$logs/record-frontend.log" 2>&1 &
fpid=$!
for url in "http://127.0.0.1:$bport/api/health" "http://127.0.0.1:$fport/"; do
  ok=""; for _ in $(seq 1 90); do curl -sf -o /dev/null "$url" && { ok=1; break; }; sleep 1; done
  [ -n "$ok" ] || { echo "$url did not come up; see $logs/record-*.log"; exit 2; }
done
(cd "$REPO" && BASE_URL="http://127.0.0.1:$fport" node scripts/record_tour.mjs "$dir" "$@")
