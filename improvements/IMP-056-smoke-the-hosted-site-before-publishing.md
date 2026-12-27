# IMP-056 Publish the hosted site only after scripts/smoke_static.sh passes on the built files

- **Category:** Engineering
- **Visual:** no
- **Priority:** P1
- **Effort:** M
- **Scope:** `.gitlab-ci.yml`, `.github/workflows/pages.yml`, `scripts/smoke_static.sh`

## Problem
`scripts/smoke_static.sh` is the only check of what readers actually get: every hosted app with no backend, the Pyodide engine against the native one (`e2e/static_engine.check.mjs`), the static pages' links, the gallery, the cross-reference map and the course click-through. Neither publisher runs it. The `.site-build` template in `.gitlab-ci.yml` runs `scripts/build_site.sh`, renames `site` to `public` and publishes. `.github/workflows/pages.yml` does the same and then only prints `du -sh` and `hosted.json`.

The job images also differ from the developer setup: `.site-build` uses `node:20` and installs unpinned `fastapi` and `pydantic`. A snapshot that is missing for one query, or a broken `bundle.zip`, would be published.

## Proposed change
Split build from publish and put the static smoke between them.

## Implementation steps
1. In `.gitlab-ci.yml`, make a `site-build` job that leaves `site/` as an artifact.
2. Add `site-smoke` on the Playwright image (`mcr.microsoft.com/playwright:v1.63.0-noble`), which downloads the artifact and runs `scripts/smoke_static.sh`.
3. Make `pages` depend on `site-smoke` and only move the artifact to `public/`. Keep `pages-preview` manual.
4. Shard `site-smoke` if it exceeds the timeout: add `--shard i/n` to `smoke_static.sh` for the per-twin loop, and run the page-level checks in shard 1 only.
5. In `.github/workflows/pages.yml`, add `npx playwright install --with-deps chromium` and `scripts/smoke_static.sh` before `upload-pages-artifact`.
6. Upload `e2e/artifacts/static*/` on failure in both.

## Acceptance criteria
- Deleting one snapshot file from `site/` before the smoke step fails the pipeline and nothing is published.
- A normal run publishes the same files as today.
- The engine check runs for each app whose `api-static/index.json` says `"engine":true`.

## Risks
The smoke needs network access to the Pyodide CDN. The run time over about 142 apps has not been measured, so the shard count is a guess until the first run. The check may find real failures that must be fixed before the next publish.
