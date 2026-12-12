#!/usr/bin/env bash
# Run one of the e2e/*.check.mjs browser checks against a live component.
#
#   e2e/run_check.sh <check> <Component> [<Component> ...]
#   e2e/run_check.sh flowpath DellIR7000 NvidiaKyber800VDC
#   e2e/run_check.sh reduced_motion GPU DellPowerStore NvidiaIGX PhysicsCDU
#
# reduced_motion (DCI-115) applies to every component: nothing may repeat for
# ever under prefers-reduced-motion, and the lit-region pulse must still run
# without it. Run it after touching motion.css or a twin's own animations.
#
# With one component, SMOKE_BACKEND_PORT / SMOKE_FRONTEND_PORT move the run
# off a port something else holds (the same variables as scripts/smoke.sh).
#
# For each component it starts the backend and the vite dev server on the
# ports in components.json (the same recipe as scripts/smoke.sh), runs
# `node e2e/<check>.check.mjs` with COMPONENT, BASE_URL and TRACE_ENDPOINT
# set, and stops both servers by PID. A busy port fails that component, as
# in smoke.sh: do not run it while that component's smoke test is running.
set -uo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CHECK="$1"; shift
[ -f "$REPO/e2e/$CHECK.check.mjs" ] || { echo "no e2e/$CHECK.check.mjs"; exit 2; }

field() {
  python3 - "$REPO/components.json" "$1" "$2" <<'PY'
import json, sys
m = [c for c in json.load(open(sys.argv[1]))["components"] if c["name"] == sys.argv[2]]
if not m:
    raise SystemExit("unknown component %r" % sys.argv[2])
print(m[0][sys.argv[3]] or "")
PY
}
port_busy() { (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null; }
kill_tree() {
  local child
  for child in $(pgrep -P "$1" 2>/dev/null); do kill_tree "$child"; done
  kill "$1" 2>/dev/null || true
}
wait_http() {
  local i
  for i in $(seq 1 "$2"); do curl -sf -o /dev/null "$1" && return 0; sleep 1; done
  return 1
}

fail=0
for name in "$@"; do
  dir="$REPO/$(field "$name" directory)" || { fail=1; continue; }
  bport="$(field "$name" backendPort)"; fport="$(field "$name" frontendPort)"
  if [ "$#" -eq 1 ]; then
    bport="${SMOKE_BACKEND_PORT:-$bport}"; fport="${SMOKE_FRONTEND_PORT:-$fport}"
  fi
  out="$REPO/e2e/artifacts/$name"; mkdir -p "$out"
  if port_busy "$bport" || port_busy "$fport"; then
    echo "[$name] port $bport or $fport is in use; retry when it is free"; fail=1; continue
  fi
  ( cd "$dir/backend"
    # Build the venv on first use, as scripts/smoke.sh does (CI starts bare).
    if ! .venv/bin/python -c "import uvicorn, fastapi" 2>/dev/null; then
      [ -x .venv/bin/python ] || python3 -m venv .venv || exit 1
      .venv/bin/python -m pip install -q -r requirements.txt || exit 1
    fi
    "$REPO/scripts/link_twinkit.sh" "$dir/backend/.venv" >/dev/null
    export PYTHONPATH="$REPO${PYTHONPATH:+:$PYTHONPATH}"
    exec .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port "$bport"
  ) >"$out/check-backend.log" 2>&1 &
  bpid=$!
  ( cd "$dir/frontend" && export API_TARGET="http://127.0.0.1:$bport" \
    && exec npx vite --port "$fport" --strictPort --host 127.0.0.1
  ) >"$out/check-frontend.log" 2>&1 &
  fpid=$!
  if wait_http "http://127.0.0.1:$bport/api/health" 90 && wait_http "http://127.0.0.1:$fport/" 90; then
    COMPONENT="$name" BASE_URL="http://127.0.0.1:$fport" TRACE_ENDPOINT="$(field "$name" traceEndpoint)" \
      ARTIFACTS="$out" node "$REPO/e2e/$CHECK.check.mjs" || fail=1
  else
    echo "[$name] servers did not come up; see $out/check-*.log"; fail=1
  fi
  kill_tree "$fpid"; kill_tree "$bpid"; wait "$fpid" "$bpid" 2>/dev/null
  for i in $(seq 1 20); do port_busy "$bport" || port_busy "$fport" || break; sleep 0.5; done
done
exit $fail
