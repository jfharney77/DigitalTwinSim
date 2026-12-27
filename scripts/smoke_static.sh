#!/usr/bin/env bash
# Run the existing smoke manifests against site/ served by a plain static
# server — no backend, no vite. Proves the hosted site works.
#
#   scripts/build_site.sh DellPowerStore PhysicsME5
#   scripts/smoke_static.sh                       every component in site/hosted.json
#   scripts/smoke_static.sh PhysicsME5 -- --grep scenario
#   scripts/smoke_static.sh --dark                the twins only, page chrome in its dark theme
#   scripts/smoke_static.sh --mobile              the twins only, on a 390x844 touch phone
#
# STATIC_PORT (default 6170 = CustomerSetup's 5170 + 1000) is the only port used.
# The physics apps download Pyodide from its CDN, so this check needs network.
set -uo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SITE="${SITE_DIR:-$REPO/site}"
PORT="${STATIC_PORT:-6170}"
[ -f "$SITE/hosted.json" ] || { echo "no $SITE/hosted.json — run scripts/build_site.sh first"; exit 2; }

names=(); pw_args=(); variant=""
while [ $# -gt 0 ]; do
  case "$1" in
    --) shift; pw_args=("$@"); break ;;
    --dark) export SMOKE_COLOR_SCHEME=dark; variant="${variant}-dark"; shift ;;
    --mobile) export SMOKE_VIEWPORT=mobile; variant="${variant}-mobile"; shift ;;
    *) names+=("$1"); shift ;;
  esac
done
if [ "${#names[@]}" -eq 0 ]; then
  mapfile -t names < <(python3 -c "import json,sys; print('\n'.join(json.load(open(sys.argv[1]))['built']))" "$SITE/hosted.json")
fi

if (exec 3<>"/dev/tcp/127.0.0.1/$PORT") 2>/dev/null; then echo "port $PORT is in use (set STATIC_PORT)"; exit 2; fi
python3 -m http.server "$PORT" --bind 127.0.0.1 --directory "$SITE" >/dev/null 2>&1 &
server=$!
trap 'kill $server 2>/dev/null' EXIT
for i in $(seq 1 20); do curl -sf -o /dev/null "http://127.0.0.1:$PORT/" && break; sleep 0.5; done

fails=0; declare -a results
for name in "${names[@]}"; do
  echo "[$name] static smoke at http://127.0.0.1:$PORT/$name/"
  (cd "$REPO" && COMPONENT="$name" BASE_URL="http://127.0.0.1:$PORT" SMOKE_PATH="/$name/" \
    SMOKE_ARTIFACTS="$REPO/e2e/artifacts/static$variant/$name" \
    SMOKE_OUTPUT="$REPO/e2e/test-results/static$variant-$name" \
    npx playwright test -c e2e/playwright.config.ts "${pw_args[@]}")
  rc=$?; [ $rc -eq 0 ] && results+=("$name pass") || { results+=("$name FAIL"); fails=$((fails+1)); }
done

# A --dark or --mobile run is about the twins' pages in that variant; the
# engine, page, gallery and course checks below do not depend on it and were
# covered by the plain run.
if [ -n "$variant" ]; then
  echo; printf '%s\n' "${results[@]}"
  [ "$fails" -eq 0 ]; exit $?
fi

# Scenario-driven apps: the Pyodide engine must answer a body nobody prebaked
# exactly as the native engine does. ENGINE_BODY overrides the probe body.
for name in "${names[@]}"; do
  grep -q '"engine":true' "$SITE/$name/api-static/index.json" 2>/dev/null || continue
  probe="${ENGINE_BODY:-{\"durationMin\":977}}"
  expect="$(mktemp)"
  python3 "$REPO/scripts/static/native_answer.py" "$name" /api/simulate "$probe" >"$expect" 2>/dev/null
  (cd "$REPO" && SITE_URL="http://127.0.0.1:$PORT" COMPONENT="$name" BODY="$probe" EXPECT_JSON="$expect" \
    node e2e/static_engine.check.mjs) && results+=("$name engine pass") || { results+=("$name engine FAIL"); fails=$((fails+1)); }
  rm -f "$expect"
done

# The static pages: every localhost link must have been resolved or disabled.
(cd "$REPO" && SITE_URL="http://127.0.0.1:$PORT" node e2e/static_pages.check.mjs) \
  && results+=("pages pass") || { results+=("pages FAIL"); fails=$((fails+1)); }

# The picture gallery on the root index: a picture on every built card, credits
# on the photos, working filter chips, and LCP under 2.5 s on a throttled link.
(cd "$REPO" && SITE_URL="http://127.0.0.1:$PORT" node e2e/gallery_lcp.check.mjs) \
  && results+=("gallery pass") || { results+=("gallery FAIL"); fails=$((fails+1)); }

# The cross-reference map: every component and reference drawn, keyboard
# selection, the sentence behind a line, and the filters.
(cd "$REPO" && SITE_URL="http://127.0.0.1:$PORT" node e2e/crossrefs.check.mjs) \
  && results+=("crossrefs pass") || { results+=("crossrefs FAIL"); fails=$((fails+1)); }

# The R740 to R770 layouts: one scale in all four plans, every part pickable by
# keyboard, sizes in mm and inches with their basis, no sideways scroll.
(cd "$REPO" && SITE_URL="http://127.0.0.1:$PORT" node e2e/server_layouts.check.mjs) \
  && results+=("server layouts pass") || { results+=("server layouts FAIL"); fails=$((fails+1)); }

# The course, clicked through: every module page, every lab stop, the Labs
# track and the capstone's coupled chain, hosted and with no backend.
(cd "$REPO" && SITE_URL="http://127.0.0.1:$PORT" node e2e/learn_clickthrough.check.mjs) \
  && results+=("learn pass") || { results+=("learn FAIL"); fails=$((fails+1)); }

echo; printf '%s\n' "${results[@]}"
[ "$fails" -eq 0 ]
