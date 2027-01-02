# IMP-053 The deploy-frontend job targets a directory that does not exist and ignores the tests

**Status (2027-01-01): built.** The job is removed; the Railway site is deployed by hand with `scripts/deploy_railway.sh`.

- **Category:** Engineering
- **Visual:** no
- **Priority:** P1
- **Effort:** S
- **Scope:** `.gitlab-ci.yml`, `DEFERRED_ACTIONS.md`

## Problem
`.gitlab-ci.yml` has a `deploy-frontend` job that runs on the default branch:

```
needs: [build-frontends]
script:
  - npm install -g @railway/cli
  - railway status
  - rm -rf frontend/dist
  - railway up --service DigitalTwinSim-frontend
```

There is no `frontend/` directory at the repo root, and `git ls-files` shows no Railway config, Dockerfile or Procfile. `railway up` would therefore upload the repository root to a service named for a single frontend. Because of `needs: [build-frontends]`, the job also starts without waiting for `pytest`, `component-index` or `budgets`, so it would deploy a tree whose tests failed.

`DEFERRED_ACTIONS.md` item 4 recorded this as "repair or remove". `validate-frontend` was since removed; `deploy-frontend` was not. It will fire the first time `main` is fast-forwarded, which CLAUDE.md lists as still pending.

## Proposed change
Remove the job, since the hosted site is already published by `pages` (GitLab) and `.github/workflows/pages.yml`. If the owner wants to keep a Railway deployment, replace it with one that names what it deploys and waits for the whole `validate` stage.

## Implementation steps
1. Confirm with the owner whether the Railway service `DigitalTwinSim-frontend` is still wanted.
2. If not: delete the job from `.gitlab-ci.yml`. It sits outside the generated `CI-FRONTENDS` markers, so `scripts/gen_ci.py` does not restore it.
3. If so: add a directory and build command that exist, drop `needs:` so stage order applies, and commit the Railway config.
4. Remove item 4 from `DEFERRED_ACTIONS.md`.
5. Add a small test in `twinkit/tests`: every `cd <dir>` and `rm -rf <dir>/...` in `.gitlab-ci.yml` refers to a directory that exists.

## Acceptance criteria
- No CI job refers to the root `frontend/` path.
- Any remaining deploy job cannot start while a `validate` job has failed.
- `python3 scripts/gen_ci.py --check` still passes.

## Risks
The Railway service's own settings (root directory, build command) live in its dashboard and were not checked, so what the job would actually publish today is unverified. Do not touch the service from the repo.
