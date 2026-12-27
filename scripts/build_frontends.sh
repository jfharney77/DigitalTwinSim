#!/usr/bin/env bash
# Build component frontends (`npm run build`: tsc, then vite build) and print a
# pass/fail table. This is what the CI job `build-frontends` runs, so a type
# error that fails here fails the pipeline.
#
#   scripts/build_frontends.sh                     every frontend in components.json
#   scripts/build_frontends.sh GPU DellPowerStore  just these
#   scripts/build_frontends.sh --changed           only frontends with changes against the base
#   scripts/build_frontends.sh --shard 2/8         shard 2 of 8 (how CI splits the work)
#   scripts/build_frontends.sh --list [...]        print what would be built, build nothing
#
# --changed composes with --shard and with names (it narrows them). The base is
# $BUILD_FRONTENDS_BASE, else $CI_MERGE_REQUEST_DIFF_BASE_SHA, else the merge
# base with main; uncommitted and untracked files count as changes. A change
# under packages/, to the root package.json or package-lock.json, or to this
# script selects everything, and so does a base that cannot be resolved.
#
# The set of frontends comes from `scripts/gen_ci.py --frontends`: status
# reference, built or partial, with a frontend/package.json. Dependencies must
# already be installed at the repo root (`npm ci`); this script installs nothing.
# Exit status is 0 only if every build passed. Failed builds' logs are printed.
set -uo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO"

changed=0 list_only=0 shard="" names=()
while [ $# -gt 0 ]; do
  case "$1" in
    --changed) changed=1 ;;
    --list) list_only=1 ;;
    --shard) shard="${2:?--shard needs i/n}"; shift ;;
    -h|--help) sed -n '2,22p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    -*) echo "unknown option $1" >&2; exit 2 ;;
    *) names+=("$1") ;;
  esac
  shift
done

if [ -n "$shard" ]; then
  index="$(python3 scripts/gen_ci.py --frontends --shard "$shard")" || exit 2
else
  index="$(python3 scripts/gen_ci.py --frontends)" || exit 2
fi

# name<TAB>directory lines for the selection.
if [ ${#names[@]} -gt 0 ]; then
  all="$(python3 scripts/gen_ci.py --frontends)"
  selected=""
  for n in "${names[@]}"; do
    row="$(printf '%s\n' "$all" | awk -F'\t' -v n="${n%/}" 'tolower($1) == tolower(n) || $2 == n')"
    if [ -z "$row" ]; then
      echo "unknown component '$n' (python3 scripts/gen_ci.py --frontends lists them)" >&2
      exit 2
    fi
    selected+="$row"$'\n'
  done
  selected="${selected%$'\n'}"
else
  selected="$index"
fi

if [ "$changed" = 1 ]; then
  base="${BUILD_FRONTENDS_BASE:-${CI_MERGE_REQUEST_DIFF_BASE_SHA:-}}"
  [ -n "$base" ] || base="$(git merge-base HEAD main 2>/dev/null || true)"
  if [ -z "$base" ] || ! git cat-file -e "$base^{commit}" 2>/dev/null; then
    echo "--changed: base '${base:-<none>}' is not available; building everything selected"
  else
    files="$( { git diff --name-only "$base"; git ls-files --others --exclude-standard; } | sort -u)"
    if printf '%s\n' "$files" | grep -Eq '^(packages/|package\.json$|package-lock\.json$|scripts/build_frontends\.sh$)'; then
      echo "--changed: shared frontend code or the lockfile changed since ${base:0:12}; building everything selected"
    else
      narrowed=""
      while IFS=$'\t' read -r name dir; do
        [ -n "$name" ] || continue
        if printf '%s\n' "$files" | grep -q "^$dir/frontend/"; then
          narrowed+="$name"$'\t'"$dir"$'\n'
        fi
      done <<<"$selected"
      selected="${narrowed%$'\n'}"
      echo "--changed: against ${base:0:12}"
    fi
  fi
fi

if [ -z "$selected" ]; then
  echo "no frontends to build"
  exit 0
fi

if [ "$list_only" = 1 ]; then
  printf '%s\n' "$selected" | cut -f1
  exit 0
fi

logs="$(mktemp -d "${TMPDIR:-/tmp}/build-frontends.XXXXXX")"
results=() failed=0 total=0
while IFS=$'\t' read -r name dir; do
  [ -n "$name" ] || continue
  total=$((total + 1))
  log="$logs/$name.log"
  start=$SECONDS
  if (cd "$dir/frontend" && npm run build) >"$log" 2>&1 </dev/null; then
    status=pass
  else
    status=FAIL
    failed=$((failed + 1))
  fi
  took=$((SECONDS - start))
  results+=("$name"$'\t'"$status"$'\t'"${took}s")
  printf '%-4s %-32s %4ss\n' "$status" "$name" "$took"
  if [ "$status" = FAIL ]; then
    sed 's/^/    | /' "$log" | tail -n 40
  fi
done <<<"$selected"

echo
printf '%-32s %-6s %s\n' "frontend" "result" "time"
printf '%-32s %-6s %s\n' "--------" "------" "----"
for r in "${results[@]}"; do
  IFS=$'\t' read -r name status took <<<"$r"
  printf '%-32s %-6s %s\n' "$name" "$status" "$took"
done
echo
echo "$((total - failed)) of $total frontends built; $failed failed"
if [ "$failed" -gt 0 ]; then
  echo "logs: $logs"
  exit 1
fi
rm -rf "$logs"
