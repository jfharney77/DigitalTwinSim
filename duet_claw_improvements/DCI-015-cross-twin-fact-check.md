# DCI-015 Same product, same number: a cross-twin fact consistency check

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-04

## Summary

Add a check that finds the same product fact stated in more than one twin
(an R760's GPU limit, an XE9680's power draw, a switch's port count) and flags
any pair that disagrees. Registered facts fail the root suite when they
disagree; a heuristic scan of the rest produces a report for a person to read.

## Motivation

- The repo has over 100 components, and many describe each other's products:
  the R760 appears in `DellPowerEdgeR760`, `DellPowerEdgeR760Thermal`,
  `PhysicsClient` and others; the XE9680 in its own twin, `PhysicsCompute`,
  `docs/COMPOSITION_DESIGN.md` and the course.
- A past commit on `add-ai-factory-twins` is titled "Correct 379 product
  claims", so wrong claims did accumulate, and a correction made in one twin
  does not reach a second twin that repeats the claim.
- Existing checks cover other ground: `tools/check_twins.py` checks each twin
  follows the house pattern; `scripts/gen_sources.py` (future enhancement 41,
  built) records where each claim came from; `compose/` asserts identities
  between coupled traces. None asks whether two twins agree about the same
  fact.

## Current state

- Product numbers live in several shapes: `Constant(value=..., unit=...,
  source=...)` in physics apps' `constants.py` (for example
  `PhysicsCompute/backend/app/constants.py`), catalog prose in each twin's
  `catalog.py`, model comments, and README text.
- `<Component>/sources.json` exists for every twin with a backend.
- `twinkit/tests/` runs in the root suite and is the natural home for a check.

## Proposed design

**Part 1: registered facts (gating).**

- A tiny helper `twinkit.facts.fact(product, quantity, value, unit, source_id,
  note="")` that returns `value`, so it can wrap a number where it is already
  used: `max_gpus = fact("PowerEdge R760", "double_wide_gpu_max", 2, "count",
  "r760-spec-sheet")`.
- Product names and quantity keys come from a small vocabulary file
  `twinkit/facts_vocab.json` so "R760" and "PowerEdge R760" are one product.
- `twinkit/tests/test_facts.py` imports every backend (as the root suite
  already does), collects registrations, normalizes units (W/kW, GB/TB, °C),
  and fails when one (product, quantity) has two values whose difference
  exceeds a per-quantity tolerance, unless one entry carries an explicit
  `supersedes` note pointing at the other.

**Part 2: heuristic scan (report only).**

- `scripts/scan_facts.py` walks backend `.py` strings and README files, finds a
  vocabulary product name within 80 characters of a number with a unit, and
  groups mentions by (product, unit, nearby keyword such as "idle", "max",
  "TDP", "ports").
- It writes `docs/FACT_SCAN.md`: clusters whose values differ, each with file
  and line, sorted by spread. Nothing fails on it; it is a reading list for the
  next verification pass, and confirmed facts get promoted into Part 1.

**Adoption:** start with the 24 narrated Dell twins' products and the physics
apps' constants that name a product; extend by family.

## Implementation steps

1. Build the vocabulary from `components.json` names plus product aliases the
   twins already use.
2. Write `scripts/scan_facts.py` and run it once; read the report and record
   which clusters are true disagreements, which are different quantities, and
   which are estimates against vendor figures.
3. Add the `fact()` helper and the test; register the facts behind every true
   disagreement found in step 2 and fix them in the twins, each fix citing its
   `sources.json` entry.
4. Wire the test into `scripts/gen_root_pytest.py`'s suite.
5. Document the helper in the per-directory guidance (future enhancement 49)
   so new twins register the facts they share.

## Acceptance criteria

- The test passes on the branch after step 3, and a deliberately conflicting
  registration in a scratch twin makes it fail with both file locations.
- The scan report lists every cluster with at least two distinct normalized
  values, with locations.
- Estimates (`estimated=True` constants) are reported separately from sourced
  values, so an estimate never overrides a vendor figure silently.
- Running the scan twice on an unchanged tree gives an identical report.

## Effort estimate

L (1 to 2 days). The helper and test are small. The time goes to the
vocabulary, to tuning the scan so its report is short enough to read, and to
resolving the first round of real disagreements with sources.

## Risks

- A heuristic scan will match different quantities as the same one; that is
  why it only reports and never fails.
- Wrapping numbers in `fact()` touches many backends; do it per family and
  avoid the NVIDIA backends' `main.py`/`models.py` while the in-flight Visual
  set holds them.
- Some disagreements are real in Dell's own documents (DCI-002 found two
  memory maxima for the R6715; DCI-011 found two memory speeds for the T160).
  The registry needs a way to record "Dell disagrees with itself" rather than
  forcing one value.

## Status history

- 2026-12-04: Proposed.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `scripts/scan_facts.py`, `scripts/facts.json`, `docs/FACT_SCAN.md`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: Facts are registered in a data file, not with a `fact()` wrapper. 18 registered; open findings listed below.
