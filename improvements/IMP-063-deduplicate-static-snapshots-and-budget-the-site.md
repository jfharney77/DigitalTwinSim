# IMP-063 Store each static answer once and put a size ceiling on the whole hosted site

- **Category:** Performance
- **Visual:** no
- **Priority:** P2
- **Effort:** M
- **Scope:** `scripts/build_static.py`, `packages/twin-ui/src/staticApi.ts`, `scripts/check_budgets.py`, `budgets.json`, `docs/STATIC_HOSTING.md`

## Problem
`scripts/build_static.py` writes one JSON file for every GET route at every reading level and scenario. Where a block has no variant for a level, the answers are byte-identical. In the `site/` directory on this machine (built 10 December, 119 apps with snapshots) there are 5,781 snapshot files totalling about 251 MB, of which 2,281 files (about 47 MB) duplicate another file in the same app. `site/` is 335 MB.

The comment in `.gitlab-ci.yml` and `pages.yml` still says 43 components, about 144 MB and 2,300 files. `scripts/check_budgets.py` budgets each app's bundle and one trace, but nothing watches the total, which is what a Pages quota counts.

## Proposed change
Write identical payloads once, list the aliases in `api-static/index.json`, and add a site-level ceiling.

## Implementation steps
1. In `build_static.py`, hash each payload; when it matches an earlier file, record `alias[<route>/<query name>] = <first path>` in the index and write nothing.
2. In `staticFetch`, look the query name up in `alias` before fetching. Keep the naming contract (`safe`, `queryName`) unchanged and update `docs/STATIC_HOSTING.md`.
3. Extend `packages/twin-ui/test/test_static_naming.py` and `staticApi.test.ts` for the alias path.
4. Add `check_budgets.py --site <dir>`: total bytes, file count and the five largest apps, with a ceiling in `budgets.json`.
5. Call it at the end of the site build job.
6. Replace the stale figures in the two CI comments with a pointer to that report.

## Acceptance criteria
- A rebuilt site has no two identical snapshot files within one app.
- `scripts/smoke_static.sh` passes unchanged.
- The build job fails when the site passes its ceiling, and prints the measured size.

## Risks
The local `site/` is older than the current tree (119 of 142 apps), so today's figure is higher and unmeasured. GitHub Pages' published size limit (understood to be 1 GB) is to confirm.
