# IMP-052 tools/check_twins.py fails with 147 problems and nothing runs it: repair it and gate on it

- **Category:** Engineering
- **Visual:** no
- **Priority:** P1
- **Effort:** M
- **Scope:** `tools/check_twins.py`, `twinkit/tests`, `PhysicsFabric/frontend/vite.config.ts`, `compose/`

## Problem
`tools/check_twins.py` is the one check that the twin pattern itself holds: required backend modules, the four lifecycle scripts and their executable bit, engine purity, vite and uvicorn ports against `ports.json`, the level store, the landing hub. Run today it exits 1 with `FAIL — 147 problem(s)`. No file in `.gitlab-ci.yml` or any test directory mentions it.

The breakdown:
- 142 lines say `index.html: hub does not list <name>`. `check_hub` looks for each quoted twin name inside `index.html`, but the hub now reads `components.json`, so the rule is stale.
- 4 lines are `compose` (no `models.py`, `engine.py`, `leveling.py` or backend tests under the pattern's names), which is a composition and not a twin.
- 1 line is `PhysicsFabric: vite port ? != registry 5207`: that config writes `port: Number(process.env.PORT ?? 5207)`, which the regex `port:\s*(\d+)` does not match.

Because the noise is total, a real drift (a missing stop script, an impure engine) would not be noticed.

## Proposed change
Make the linter pass on today's tree for the right reasons, then run it inside `pytest`.

## Implementation steps
1. Replace `check_hub` with a check that `index.html` loads `components.json`, or delete it and rely on `scripts/gen_components.py --check`.
2. Exempt `compose` from `BACKEND_MODULES` through an explicit allowlist with a reason, keyed on the `composition` family in `components.json`.
3. Teach the port regex the form in `PhysicsFabric/frontend/vite.config.ts` (an environment override with a default); the comment there explains why the override exists, so keep it.
4. Extend the engine purity list to cover `datetime` and `random` only if a dry run shows no true engine violations; otherwise leave it.
5. Add `twinkit/tests/test_check_twins.py`: the tool returns 0 on the repo, and returns 1 on a temporary copy with a stop script removed, a wrong port and an impure import.

## Acceptance criteria
- `python3 tools/check_twins.py` exits 0 and prints the conforming count.
- The new test is collected by the `twinkit` CI shard.
- Each of the three planted faults produces a message naming the component.

## Risks
Some rules duplicate `test_ports_registry` in `CustomerSetup/tests/test_links.py`. Keeping both is cheap, but they must agree on `knownCollisions`.
