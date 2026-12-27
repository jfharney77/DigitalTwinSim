# IMP-058 Shard the e2e-smoke CI job from gen_ci.py so it can finish and become a real gate

- **Category:** Engineering
- **Visual:** no
- **Priority:** P2
- **Effort:** M
- **Scope:** `.gitlab-ci.yml`, `scripts/gen_ci.py`, `scripts/smoke.sh`

## Problem
`e2e-smoke` in `.gitlab-ci.yml` runs `scripts/smoke.sh --all` as one job with `timeout: 90m` and `allow_failure: true`. `--all` takes the components one at a time: it starts a backend and a vite server, runs Playwright, and waits for the ports to free, building a venv first when there is none, which on a CI runner is always.

The comment above the job is out of date: it says "only GPU and DellPowerEdgeR760 have manifests yet" and speaks of about 40 backends. There are 142 `frontend/smoke.json` files. At 90 minutes the average budget would be about 38 seconds per component including a venv install, which I doubt is met (not measured). Meanwhile `allow_failure` means a broken route never blocks a merge.

The sibling job `e2e-reduced-motion` already solves the sharding: `scripts/gen_ci.py` writes it with `parallel: 11`.

## Proposed change
Generate `e2e-smoke` the same way, install Python dependencies once per shard, and record when it may stop allowing failure.

## Implementation steps
1. Add `# BEGIN CI-E2E-SMOKE` / `# END` markers and render the job from `scripts/gen_ci.py`, sharded like `build-frontends`.
2. Let `scripts/smoke.sh` accept several component names and print the same results table as `--all`.
3. In `before_script`, create one venv with the union of the requirements, and let `smoke.sh` use it when `SMOKE_VENV` is set.
4. Replace the stale comment with the generated shard list.
5. Keep `allow_failure: true` until one green run, then remove it in a follow-up and say so in the comment.
6. Extend `gen_ci.py --check` coverage in its existing test.

## Acceptance criteria
- Every component with a manifest appears in exactly one shard.
- Each shard finishes inside its timeout on the first run.
- `python3 scripts/gen_ci.py --check` fails if the block is edited by hand.

## Risks
The job has not had a green run on CI runners (its own comment says so), so environment failures are likely at first. Components in `knownCollisions` must not land in one shard running in parallel; today each shard is serial, so this holds.
