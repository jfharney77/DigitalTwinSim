#!/usr/bin/env bash
# Run the backend tests in parallel, one pytest process per component.
#
#   scripts/test_backends.sh                 everything `pytest` at the root runs
#   scripts/test_backends.sh --shard 2/8     shard 2 of 8 (how GitHub splits the work)
#   scripts/test_backends.sh DellIR7000 GPU  just these paths
#
# JOBS sets how many run at once (default: the number of processors, at most
# 12). The list comes from `scripts/gen_ci.py --pytest`. Prints one line per
# path, then the output of every failure; exits non-zero if any path failed.
set -uo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO"

case "${1:-}" in
  -h|--help) sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
  --shard) units="$(python3 scripts/gen_ci.py --pytest --shard "${2:?--shard needs i/n}")" || exit 2 ;;
  "") units="$(python3 scripts/gen_ci.py --pytest)" || exit 2 ;;
  -*) echo "unknown option $1" >&2; exit 2 ;;
  *) units="$(printf '%s\n' "$@")" ;;
esac
[ -n "$units" ] || { echo "nothing to test"; exit 2; }

cores="$(nproc)"
jobs="${JOBS:-$(( cores < 12 ? cores : 12 ))}"
LOGS="$(mktemp -d)"
export LOGS
trap 'rm -rf "$LOGS"' EXIT

run_unit() {
  local log="$LOGS/${1//\//_}.log" start=$SECONDS rc
  python3 -m pytest -q -p no:cacheprovider "$1" >"$log" 2>&1
  rc=$?
  if [ $rc -eq 0 ]; then
    rm "$log"; printf 'ok    %4ss  %s\n' $((SECONDS - start)) "$1"
  else
    printf 'FAIL  %4ss  %s (pytest exit %s)\n' $((SECONDS - start)) "$1" $rc
  fi
}
export -f run_unit
printf '%s\n' "$units" | xargs -P "$jobs" -I{} bash -c 'run_unit "$1"' _ {}
status=$?

shopt -s nullglob
failed=("$LOGS"/*.log)
for log in "${failed[@]}"; do
  echo; echo "==== $(basename "$log" .log)"; tail -80 "$log"
done
echo; echo "$(printf '%s\n' "$units" | wc -l) paths, ${#failed[@]} failed"
[ ${#failed[@]} -eq 0 ] && [ $status -eq 0 ]
