# IMP-051 Node-backed course and scenarios tests skip silently in the CI pytest shards

- **Category:** Engineering
- **Visual:** no
- **Priority:** P1
- **Effort:** S
- **Scope:** `.gitlab-ci.yml`, `Learn/tests`, `scenarios/tests`, `twinkit/tests/test_glossary.py`

## Problem
The `pytest` job in `.gitlab-ci.yml` runs on `image: python:3.12` and installs only Python packages. That image ships no Node. Three test files run the site's JavaScript under `node` and call `pytest.skip` when it is missing: `Learn/tests/test_progress.py`, `Learn/tests/test_itemstats.py` and `scenarios/tests/test_scenarios.py`. `twinkit/tests/test_glossary.py` does the same for the search in `glossary.html`.

Measured here by running the first three with `node` removed from `PATH`: **9 passed, 39 skipped**, exit status 0. So in CI the progress store, the item statistics and almost the whole basket check are never exercised, and the `Learn` and `scenarios` shards go green. `LEARN_REQUIRE_TRACES=1` closed the same hole for twin traces but does not cover Node.

## Proposed change
Give the shards that need Node a Node, and make a missing one fail in CI.

## Implementation steps
1. In `.gitlab-ci.yml`, add to the `pytest` job's `before_script` a Node install that runs only for the `Learn`, `scenarios` and `twinkit` shards (apt `nodejs`, or copy the binary from the `node:24` image as a dependency). `twinkit/tests/test_twin_ui_unit.py` needs Node 22.18 or later to run `.ts`, so prefer Node 24.
2. Add one helper, `require_node()`, in `twinkit/testing.py`: it returns the path, skips locally, and fails when `REQUIRE_NODE=1` or `CI` is set.
3. Replace the four local `_node()` / `shutil.which` blocks with it.
4. Set `REQUIRE_NODE: "1"` in the job's `variables`.
5. Add a test of the helper covering both behaviours, so the mutation test in `twinkit/tests` still has a negative case.

## Acceptance criteria
- With `REQUIRE_NODE=1` and no `node` on `PATH`, the three files fail and name Node in the message.
- Without the variable, they skip as today.
- The `Learn` and `scenarios` CI shards report zero skips for Node.

## Risks
Tests that have been skipping in CI may fail on the runner for the first time. Whether the CI runners have ever run these shards is unverified (CLAUDE.md says the frontend job has not yet run on a real runner).
