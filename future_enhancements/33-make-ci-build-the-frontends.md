# 33. Make CI build the frontends

- **Category:** Verification
- **Effort:** small (a day or two)
- **Status:** proposed

## Problem

`.gitlab-ci.yml`'s `validate-frontend` job runs `cd frontend` at a path that does not exist. It has never passed, so no frontend is built in CI and a type error can reach the default branch.

## Proposal

Replace the job with a matrix over every `*/frontend`, running `npm ci` once at the root and `npm run build` per workspace.

## Design notes

- Generate the matrix from `components.json` so a new twin is covered without a hand edit.
- Cache `node_modules` keyed on the root lockfile.
- Fix the root `package-lock.json` first: it does not list the workspaces added since September.

## Acceptance checks

- A deliberate type error in one frontend fails the pipeline.
- The job list in CI equals the set of built components (a `--check` script).

## Risks and open questions

- Ninety builds are slow; shard them and build only changed workspaces on merge requests.
