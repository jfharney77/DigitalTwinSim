# DCI-050 Which lessons hinge on a guess: a sensitivity sweep over every estimated constant

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-05

## Summary

The sixteen physics twins hold about 377 constants marked
`estimated=True` (counted with `git grep "estimated=True"` over
`Physics*/backend/app/constants.py`). Each twin's labs already say what
must be true: `REFERENCE_SOLUTIONS` must pass and `GAMING_ATTEMPTS` must
fail. Nothing says which of those outcomes would flip if a guessed constant
were a little wrong. This item adds one script that perturbs each estimated
constant by fixed factors, re-grades every lab and re-runs every guided
scenario's headline check, and writes a ranked report: the guesses the
lessons actually rest on, and the guesses nothing depends on.

## Motivation

- It turns "illustrative, not cycle-accurate" into something measurable: a
  lesson that survives every constant at ½× and 2× is robust; one that
  flips at 0.8× is resting on a guess and should say so, or have the guess
  sourced first.
- It ranks the research queue. `future_enhancements/42` (open the primary
  documents the agents could not) and `/41` (machine-readable sources) list
  what is unsourced; this says which unsourced numbers matter, so sourcing
  starts there.
- It is a safety net for the catalog's own physics items: DCI-018, DCI-023,
  DCI-033 and DCI-048 each replace estimates with derived values; the
  report shows which labs they will move before anyone edits them.
- Distinct from `/38` (property-based tests check invariants hold for any
  input; this checks that teaching outcomes hold under constant error), from
  DCI-025 (golden digests catch any change; this measures which changes
  matter) and from DCI-030 (units).

## Current state

All paths on `add-ai-factory-twins`.

- Every physics twin's `constants.py` has `CONSTANTS: dict[str, Constant]`
  with `value`, `unit`, `source`, `estimated`, `blurb`, and
  `def value(name) -> float: return CONSTANTS[name].value`, imported by the
  engines as `from .constants import value as C`. Because `C` reads the dict
  at call time, overriding a value in the dict for one run is enough; no
  engine change is needed.
- Eighteen components have `backend/app/labs.py` with `LABS`,
  `REFERENCE_SOLUTIONS` and `GAMING_ATTEMPTS`, graded through
  `twinkit.labs.grade(lab, metrics)`: DellAlienware,
  DellPowerEdgeR760Thermal and sixteen Physics twins.
- Guided scenarios (`presets.py`) carry narration and a question but no
  machine-checkable headline; their tests in `tests/test_engine.py` assert
  the headline numbers.
- No script varies constants or reports sensitivity.

## Proposed design

### `scripts/sensitivity.py`

```
for twin in twins_with(labs.py):
    import twin's constants, labs, engine (fresh module state per twin)
    baseline = grade every (lab, reference) and (lab, gaming attempt)
    for name, c in CONSTANTS.items() if c.estimated:
        for f in (0.5, 0.8, 1.25, 2.0):
            with override(CONSTANTS, name, c.value * f):
                outcome = grade every pair again
            record flips: reference now fails, or gaming attempt now passes,
                          plus the metric margin that moved most
```

- `override` is a context manager that swaps one `Constant` with a copy at
  the new value and restores it in `finally`.
- Constants that are fractions, probabilities or clamps (unit `"fraction"`,
  `"—"`, or a name ending `_clamp`) are perturbed in logit or log space and
  clipped to their valid range, so 2 × 0.985 does not become 1.97.
  The script lists the constants it clipped.
- Margin: `twinkit.labs` criteria are thresholds; the record keeps, for each
  pair, how far the graded metric sits from its threshold at baseline and
  after the change, so "flips at 2×" and "comes within 1 % at 1.25×" are
  both visible.
- Runtime: about 377 constants × 4 factors × (labs × attempts) engine runs.
  Each trace is pure and fast; the script runs twins in parallel processes
  and finishes in minutes. It is a developer tool and a scheduled CI job, not
  part of the test suite.

### Output

`docs/ESTIMATE_SENSITIVITY.md`, generated, committed:

1. **Load-bearing guesses:** constants that flip any lab outcome at 0.8× or
   1.25×, with the lab, the direction and the margin; sorted by how many
   outcomes they flip.
2. **Moderate:** flips only at 0.5× or 2×.
3. **Inert:** no outcome moves; candidates to delete or merge.
4. A per-twin summary line (n estimated, n load-bearing).

And `docs/estimate_sensitivity.json` with the same data for the twins'
pages, so a later item can show a "this lesson rests on a guess" marker on
the constants panel. Drawing that marker is out of scope here.

### Guided scenarios

Phase two (inside the L estimate): add an optional `headline(trace) -> bool`
to each guided scenario in `presets.py` that encodes the claim its narration
makes (for example "the static fabric drops, the adaptive one does not"),
so the sweep covers the tours as well as the labs. Twins without it are
listed as uncovered rather than skipped silently.

## Implementation steps

1. `override()` in `twinkit/testing.py` with its own test (restores on
   exception).
2. `scripts/sensitivity.py` over the eighteen lab twins; clipping rules;
   parallel runner; JSON and Markdown writers.
3. Run it; commit the first report; read the top of it and file each
   load-bearing guess as a sourcing task (one line each in the report's
   "next" section).
4. `headline()` for the physics twins' guided scenarios, starting with
   PhysicsFabric and PhysicsCDU, whose constants catalog items DCI-048 and
   DCI-018 are about to replace.
5. A weekly CI job that regenerates the report and fails only if a
   *sourced* constant (estimated=False) has become load-bearing at 0.8× or
   1.25×, which would mean a lab is tuned to a knife edge.

## Acceptance criteria

- The script runs every lab twin, perturbs every estimated constant at the
  four factors, and restores all constants (checked by re-grading the
  baseline at the end and comparing).
- The report lists, for every flip, the twin, constant, factor, lab, attempt
  and margin, and is reproducible byte for byte on a second run.
- No engine or lab file is changed by this item except the optional
  `headline()` functions.

## Effort estimate with reasoning

L (1 to 2 days). The override is trivial because every engine reads
constants through `value()` at call time. The work is the clipping rules for
bounded constants, a margin measure that reads `twinkit.labs` criteria, the
parallel runner, and writing the scenario headlines.

## Risks

- Some engines may cache a constant at import time (a module-level
  `X = C("...")`). The script detects this by checking that an override
  changes at least one metric somewhere for that twin, and reports constants
  read at import as "not swept", to be fixed by moving the read inside the
  function.
- One-at-a-time perturbation misses interactions (two guesses wrong in the
  same direction). A later pass can sample pairs among the load-bearing set
  only.
- A long list of "load-bearing" items could read as an attack on the twins.
  The report frames it as the sourcing queue, which is what it is.

## Status history

- 2026-12-05: Proposed. Counted estimated constants and lab files on
  `add-ai-factory-twins` (bf67a14); checked that engines read constants via
  `value()` at call time in PhysicsFabric.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `scripts/sensitivity.py`, `docs/ESTIMATE_SENSITIVITY.md`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: Six lab twins with inline constants not swept. No weekly CI job.
