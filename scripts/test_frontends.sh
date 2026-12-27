#!/usr/bin/env bash
# Run `npm test` in every component frontend that declares a test script.
#
#   scripts/test_frontends.sh              every frontend with a "test" script
#   scripts/test_frontends.sh PhysicsData  only these components
#
# These are the pure drawing helpers' unit tests (layout, counts, captions),
# mostly under Node's own runner against a fixture the component's backend
# suite keeps equal to its engine. packages/twin-ui has its own job. Needs the
# root install (`npm ci`) and Node 24. Prints one line per component and exits
# non-zero if any fails.
set -uo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO"
if [ $# -gt 0 ]; then names=("$@"); else
  mapfile -t names < <(grep -l '"test"[[:space:]]*:' */frontend/package.json | cut -d/ -f1 | sort)
fi
fail=0
for name in "${names[@]}"; do
  if out="$(cd "$name/frontend" && npm test 2>&1)"; then
    echo "ok    $name"
  else
    echo "FAIL  $name"; printf '%s\n' "$out" | tail -40; fail=1
  fi
done
[ "${#names[@]}" -gt 0 ] || { echo "no frontend declares a test script"; exit 1; }
exit $fail
