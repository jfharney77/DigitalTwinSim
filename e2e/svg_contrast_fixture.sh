#!/usr/bin/env bash
# DCI-035 acceptance: the rendered SVG-label contrast pass on a fixture page.
#   e2e/svg_contrast_fixture.sh
# Serves e2e/fixtures/svg_contrast/ on a spare port, runs the smoke spec on it
# with SMOKE_SVG_CONTRAST=report (must pass and print the bad label) and then
# =enforce (must fail on exactly that label), and stops the server by PID.
set -uo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PORT="${FIXTURE_PORT:-15399}"
OUT="$(mktemp -d)"
python3 -m http.server "$PORT" --bind 127.0.0.1 -d "$REPO/e2e/fixtures/svg_contrast" >/dev/null 2>&1 &
SERVER=$!
trap 'kill $SERVER 2>/dev/null; rm -rf "$OUT"' EXIT
for i in $(seq 1 20); do curl -sf -o /dev/null "http://127.0.0.1:$PORT/" && break; sleep 0.25; done
run() {
  (cd "$REPO" && COMPONENT=SvgContrastFixture BASE_URL="http://127.0.0.1:$PORT" \
    SMOKE_MANIFEST="$REPO/e2e/fixtures/svg_contrast/smoke.json" SMOKE_SVG_CONTRAST="$1" \
    SMOKE_ARTIFACTS="$OUT/art" SMOKE_OUTPUT="$OUT/$1" SMOKE_TRACE=off \
    npx playwright test -c e2e/playwright.config.ts) >"$OUT/$1.log" 2>&1
}
fail=0
run report;  rc=$?
if [ $rc -eq 0 ] && grep -q 'busy block' "$OUT/report.log"; then echo "report:  passes and names the bad label"; else echo "report:  FAILED (rc=$rc)"; cat "$OUT/report.log"; fail=1; fi
run enforce; rc=$?
if [ $rc -ne 0 ] && grep -q 'svg-text-contrast.*busy block' "$OUT/enforce.log" && ! grep -q 'plated block\|idle block\|halo label\|faded block\|pulsing block\|"name\|42 W' "$OUT/enforce.log"; then
  echo "enforce: fails on the bad label only"
else echo "enforce: FAILED (rc=$rc)"; cat "$OUT/enforce.log"; fail=1; fi
exit $fail
