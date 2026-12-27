# IMP-059 Pin the Python packages and the Node version: every install floats and CI mixes Node 20 and 24

- **Category:** Engineering
- **Visual:** no
- **Priority:** P2
- **Effort:** M
- **Scope:** root, `*/backend/requirements.txt`, `.gitlab-ci.yml`, `.github/workflows/pages.yml`

## Problem
There are 142 `backend/requirements.txt` files and every line in the common ones is a floor: `fastapi>=0.110`, `pydantic>=2.6`, `pytest>=8.0`, `httpx>=0.27`, `uvicorn[standard]>=0.29`. There is no lock or constraints file. CI installs the same floors with `pip install -q`. A new FastAPI or pydantic release can therefore break every shard, or change a served answer and trip the golden digests (`twinkit/golden.py` hashes the responses), with no commit to point at.

On the JavaScript side `package-lock.json` pins packages, but not the runtime: `.gitlab-ci.yml` uses `node:20` for `build-frontends`, `deploy-frontend` and the site build, `node:24` for the unit tests, and `pages.yml` asks for 20. This machine has Node 24.14.0. `package.json` has no `engines` field and there is no `.nvmrc`. Node 20 is past its end of life.

## Proposed change
One constraints file for Python and one declared Node version, used everywhere.

## Implementation steps
1. Write `constraints.txt` at the root with exact versions of the packages above plus `hypothesis`, `anthropic` and their dependencies, taken from a venv where the whole suite is green.
2. Pass `-c ../../constraints.txt` in the start scripts, `scripts/smoke.sh`, and every `pip install` in both CI systems.
3. Add `.nvmrc` with 24 and `"engines": {"node": ">=24"}` to the root `package.json`.
4. Change the `node:20` images and `node-version` to 24.
5. Add a test in `twinkit/tests`: every Node image and `node-version` in the CI files matches `.nvmrc`, and every requirement name appears in `constraints.txt`.
6. Document the upgrade step: edit the constraint, run `python3 scripts/golden.py --check`, commit both.

## Acceptance criteria
- A fresh venv installs the same versions on two days.
- No CI file names a Node version other than the one in `.nvmrc`.
- The full suite and `scripts/build_frontends.sh` pass under Node 24.

## Risks
Pinned versions go stale and need a periodic bump. The Pyodide build ships its own pydantic, which this does not control; `e2e/static_engine.check.mjs` remains the check for that difference.
