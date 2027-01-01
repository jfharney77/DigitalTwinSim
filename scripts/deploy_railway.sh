#!/usr/bin/env bash
# Put the assembled static site (scripts/build_site.sh) on Railway.
#
#   scripts/build_site.sh && scripts/deploy_railway.sh           upload and deploy
#   SITE_DIR=/tmp/site scripts/deploy_railway.sh --prepare DIR   only lay the upload out in DIR
#
# One service and one port serve every twin: each is a folder of plain files,
# and the engines run in the visitor's browser (docs/STATIC_HOSTING.md). The
# project and the service are the ones `railway link` chose for this checkout.
# This replaces what the service shows. To go back, redeploy the earlier
# deployment in Railway's dashboard.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SITE="${SITE_DIR:-$REPO/site}"
SERVICE="${RAILWAY_SERVICE:-DigitalTwinSim-frontend}"
[ -f "$SITE/hosted.json" ] || { echo "no $SITE/hosted.json: run scripts/build_site.sh first" >&2; exit 2; }

prepare_only=0
if [ "${1:-}" = "--prepare" ]; then
  prepare_only=1; UP="${2:?--prepare needs a directory}"; mkdir -p "$UP"
else
  UP="$(mktemp -d)"; trap 'rm -rf "$UP"' EXIT
fi

# The service's root directory on Railway is frontend/, so the upload has one.
rm -rf "$UP/frontend"; mkdir -p "$UP/frontend"
cp "$REPO/deploy/railway/Dockerfile" "$REPO/deploy/railway/Caddyfile" "$UP/frontend/"
cp -al "$SITE" "$UP/frontend/site" 2>/dev/null || { rm -rf "$UP/frontend/site"; cp -r "$SITE" "$UP/frontend/site"; }
echo "$(find "$UP/frontend/site" -type f | wc -l) files, $(du -sh "$UP/frontend/site" | cut -f1)"
[ "$prepare_only" = 1 ] && exit 0

cd "$REPO"
project="$(railway status --json | python3 -c 'import json,sys; print(json.load(sys.stdin)["id"])')"
railway up "$UP" --path-as-root --no-gitignore --project "$project" --environment production \
  --service "$SERVICE" --ci --message "site at $(git rev-parse --short HEAD)"
