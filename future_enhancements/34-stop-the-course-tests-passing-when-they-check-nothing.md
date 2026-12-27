# 34. Stop the course tests passing when they check nothing

- **Category:** Verification
- **Effort:** small (a day or two)
- **Status:** built 2026-11-27 — ten vacuous paths fixed; twins are read in-process; the suite prints what it compared and `LEARN_REQUIRE_TRACES=1` is set in CI.

## Problem

The `Learn` CI shard passes vacuously: its trace helper returns `None` when a twin has no virtual environment and the callers `continue`. The tests that pin the course's numbers check nothing in CI.

## Proposal

Make a missing environment a visible skip locally and a failure in CI.

## Design notes

- Replace the silent `continue` with `pytest.skip(reason)`.
- In CI set `LEARN_REQUIRE_TRACES=1`, under which a missing environment fails.
- Have the shard create the environments it needs, or import engines in-process as `compose/loader.py` does.

## Acceptance checks

- With one twin's environment removed, the local run reports a skip naming it and the CI run fails.
- The shard's summary prints how many numbers were actually compared.

## Risks and open questions

- In-process import shares one interpreter; reuse the root `conftest.py` mechanism that lets `app` packages take turns.
