# DCI-025 Golden trace digests: a refactor cannot quietly change a twin's story

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-04

## Summary

Every twin's trace is pure, deterministic data, and the repo checks that the
same input gives the same output twice in one run. Nothing checks that today's
output is the same as yesterday's. A change to a shared helper in `twinkit/`,
a constant, or a reading-level text can alter what 100 twins say, and only the
invariant tests stand guard, which allow many different stories. Record a
small digest of every route's answer for every twin, commit the digests, and
fail the root suite when an answer changes without the digest being accepted
on purpose. The diff names the twin, the route, the first changed step and the
field.

## Motivation

- The repo has been through large cross-cutting changes (`twinkit/`
  extraction, 379 corrected product claims, reading levels everywhere). Each is
  the kind of change where an unintended edit to a twin's numbers or prose
  passes every invariant.
- The catalog itself is about to add model changes that should move numbers on
  purpose (DCI-018, DCI-023, DCI-024). A digest makes "what moved" a reviewable
  list instead of a guess.
- `compose/` couples twins by data; a silent change in one twin's output can
  shift another's. Digests make that visible at the source.

## Current state

- `twinkit/testing.py` (`add-ai-factory-twins`) has `assert_deterministic`:
  runs a simulation twice in one process and compares dumps. It cannot see a
  change between commits.
- `scripts/build_static.py` already enumerates every GET route at every
  reading level and scenario through `twinkit.static_dispatch`, and prebakes
  known POST bodies, to host a frontend with no backend. Its output
  (`api-static/`) is generated and never committed.
- `scripts/gen_root_pytest.py` makes one root pytest run every component's
  tests; `tools/check_twins.py` lints the twin pattern (scripts, ports,
  purity); neither records outputs.
- `components.json` lists 115 components (105 built), 109 with a trace
  endpoint.
- Checked against `future_enhancements/33` (CI builds the frontends), `34`
  (course tests that check nothing), `36` (negative tests for invariant
  helpers), `38` (property-based tests) and `40` (bundle and payload budgets):
  none records or compares outputs across commits.

## Proposed design

### What is recorded

For each component and each request that `static_dispatch` can enumerate
(the same set `build_static.py` writes), compute a canonical JSON of the
response (sorted keys, floats rounded to 9 significant digits to avoid
platform noise in the last bit, no timestamps) and store:

```json
{
  "component": "PhysicsStorage",
  "route": "/api/simulate?level=3&preset=powerstore",
  "sha256": "…",
  "steps": 168,
  "head": ["phase or t_h of the first 3 states"],
  "tail": {"final state's numeric fields": "…"}
}
```

One file per component, `golden/<Component>.json`, sorted by route. Digests
plus a few fields, not whole traces, so the files stay small (target under
200 KB per component; budget checked as in `future_enhancements/40`).

### How it is checked

- `scripts/golden.py --check`: recompute and compare. On mismatch it
  re-runs that one request, diffs against the stored head and tail, and prints
  the first differing state index and field, then the route to run for the
  full trace.
- `scripts/golden.py --accept <Component> [--route …]`: rewrite digests for an
  intended change. The commit message names the reason; reviewers see the
  `golden/` diff beside the code diff.
- A root-suite test (generated like the conftests) runs `--check` for each
  component, so the existing single `pytest` covers it.

### Scope rules

- Only deterministic routes; anything marked live (the GPU twin's CUDA live
  sessions, spec_08) is skipped through the same `static.json` skip list
  `build_static.py` uses.
- Prose counts: reading-level text is part of the story, so it is hashed. A
  pure wording change is accepted with `--accept`, which is the point.
- Float rounding is the one normalisation; anything else that varies by
  platform is a bug to fix in the twin, not to mask.

## Implementation steps

1. Factor `build_static.py`'s route enumeration into a function both scripts
   call, so the two can never disagree about what exists.
2. Write `scripts/golden.py` (record, check, accept, diff).
3. Generate `golden/` for every built component; check the total size.
4. Add the generated root test; document the accept workflow in
   `docs/LIFECYCLE.md` and the root CLAUDE.md's testing section.
5. Run the full root suite twice on a clean checkout to confirm no flakes.

## Acceptance criteria

- `scripts/golden.py --check` passes on a clean checkout and fails if any one
  constant in any twin's `constants.py` is changed.
- The failure names the component, route, first differing step and field.
- `--accept` for one component rewrites only that component's file.
- The root suite's run time grows by less than a minute.
- Total `golden/` size stays under 10 MB.

## Effort estimate with reasoning

L (1 to 2 days). The enumeration exists; the work is canonicalisation,
making ~110 components pass deterministically (some may surface real
nondeterminism that needs fixing first), the diff output, and the generated
tests.

## Risks

- Digest churn: every legitimate model change needs an accept step. That is
  the intended friction, but it must be one command.
- Hidden nondeterminism (set ordering, dict iteration over sets, float sums in
  different orders) will appear when first run; budget time to fix, not mask.
- Large POST spaces cannot be enumerated; only prebaked bodies are covered,
  as with static hosting.

## Status history

- 2026-12-04: Proposed.
- 2026-12-05 04:00 ET check: **In progress.** John's `bf67a14` on
  `add-ai-factory-twins` ("Failure scenarios for the NVIDIA twins", spec 51)
  pins each NVIDIA twin's happy-path trace to a sha256 in that twin's
  `backend/tests/test_scenarios.py` (`HAPPY_SHA256`, `HAPPY_DIGESTS` or
  `HEALTHY_SHA256`, per reading level where the twin has levels; 28 test
  files carry such a pin). That is this item's core mechanism, on about 20
  of roughly 110 components, for the default route only. Still missing:
  the shared `scripts/golden.py` (record, check, accept), the committed
  `golden/` store, the first-differing-step diff, coverage of every route
  `build_static.py` enumerates, and one canonicalisation (each twin's
  `_digest` hand-rolls its own JSON dump; some hash the served body, some the
  engine's list, some include the level). Next step: factor the twenty
  `_digest` helpers into one `twinkit.golden.digest()` with a fixed
  canonical form, re-pin those twins with it (their digests change once, on
  purpose), then build `golden.py` on top.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `twinkit/golden.py`, `scripts/golden.py`, `<C>/backend/tests/golden.json`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: `compose` is not recorded (its tests are laid out differently). Stores live per component, not in a root folder.
