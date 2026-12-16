# IMP-061 Run the 12-minute root pytest across cores with pytest-xdist

- **Category:** Performance
- **Visual:** no
- **Priority:** P2
- **Effort:** M
- **Scope:** `pytest.ini`, `conftest.py`, `twinkit/testing.py`, a new root test-requirements file

## Problem
CLAUDE.md puts the root `pytest` at about 17,800 tests and 12 minutes, and asks that the whole repo be green before anything is pushed. It runs in one process. This machine reports 16 cores. No `requirements.txt`, `pytest.ini` or CI job mentions `xdist`, and CI gets parallelism only by sharding one job per component.

The suite is already shaped for process-level parallelism: the components take turns holding the module name `app` through `activate_backend_for` in the root `conftest.py`, which works inside any single process.

## Proposed change
Support `pytest -n auto` from the repo root, distributing by file, and make it the documented local command.

## Implementation steps
1. Add `pytest-xdist` to a root `requirements-dev.txt`.
2. Run `pytest -n auto --dist loadfile` and list the failures.
3. Fix the sources of cross-worker interference. Likely candidates to check: tests that write inside the repo (generator tests, `GPU/backend/sessions`), tests that bind ports, and the Hypothesis database directory.
4. For any test that must run alone, mark it `xdist_group` and use `--dist loadgroup`.
5. If `app` swapping costs too much per worker, group by component directory in a `pytest_collection_modifyitems` hook so one worker imports each backend once.
6. Record the measured before and after times in CLAUDE.md's "Verifying the whole repo" block.

## Acceptance criteria
- `pytest -n auto` passes ten times in a row.
- The collected test count equals the serial run's.
- Wall time on this machine is under a third of the serial time.
- Plain `pytest` still works without xdist installed.

## Risks
The 12-minute figure and the test count come from CLAUDE.md and were not re-measured. Collection happens once per worker, and with 142 backends it may dominate, which would cap the speed-up. Order-dependent tests may surface; they are real defects but may take longer than the effort estimate.
