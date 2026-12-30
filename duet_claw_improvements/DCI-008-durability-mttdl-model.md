# DCI-008 Durability model: MTTDL and the odds of data loss

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** XL, deep reasoning (about 500k to 1M tokens of derivation and verification)
- **Added:** 2026-12-04

## Summary

Replace the storage twins' unitless risk index with a real durability model:
mean time to data loss (MTTDL) and the probability of losing data within a
year, derived from drive failure rates, rebuild times, unrecoverable read
errors, and the protection scheme. Cover RAID 5, 6 and 10 for the PowerVault
twin and erasure-coded protection (such as +2d:1n) for PowerScale.

## Motivation

The storage twins already show that rebuilds are slow and that a second failure
during a rebuild is the danger. They stop at a deliberately unitless index, so a
learner cannot answer the question a buyer asks: "how likely am I to lose data
with this design?" The arithmetic behind that answer (Markov chains over
failure and repair, the URE term that makes large RAID 5 arrays risky, why wide
erasure codes across nodes beat RAID inside one box) is one of the best
mental models in storage, and it is hard to get right.

## Current state

- `PhysicsME5/backend/app/engine.py`: rebuild time from drive size and
  `rebuild_mbps`, `FAILURE_TOLERANCE` per RAID level, and a 0–100 exposure
  index ("hours of exposure × a weight").
- `PhysicsME5/backend/app/presets.py` line ~501 states it plainly: "Unitless
  index, not P(loss), not AFR-derived".
- `PhysicsStorage/` models the queueing knee and the rebuild inversion.
- `DellPowerScale/` explains per-file protection in prose; no numbers.
- `DellPERC13/` models the controller's write path, not durability.
- No twin computes MTTDL or P(loss).

## Proposed design

1. **Shared pure module** (`twinkit/durability.py`): continuous-time Markov
   chain per protection group, states = number of concurrent failures, failure
   rate `(n − i)·λ` and repair rate `μ_i` from rebuild time. Solve for MTTDL
   exactly (small linear system), not with the textbook closed-form shortcut,
   and check against the closed forms where they apply.
2. **URE term:** probability that a rebuild reads an unrecoverable sector,
   from bytes read and the drive's spec (for example 1 in 10^15 bits), added as
   a loss transition from the last-tolerated state.
3. **Correlated failure:** an optional factor for batch effects and the higher
   failure rate under rebuild load, clearly labelled as an estimate.
4. **Erasure coding across nodes:** groups of `k + m` with node-level and
   drive-level failure domains, so PowerScale's protection can be compared with
   RAID inside one ME5 enclosure.
5. **Outputs:** MTTDL in years, P(loss) over 1 and 5 years
   (`1 − exp(−t / MTTDL)`), and the dominant loss path in words.
6. **Wiring:** PhysicsME5 shows real numbers beside its index (keep the index
   for continuity at first); PowerScale gains a protection explorer.

## Implementation steps

1. Derivation document: chain structure, parameter sources (published AFR
   studies, drive datasheet URE specs, Dell rebuild guidance), the time-scale
   argument, and where the model is known to be optimistic.
2. Independent second pass that re-derives every formula and checks every
   number.
3. Implement `durability.py` with property tests (below).
4. Wire into PhysicsME5, then PowerScale.
5. Copy for each reading level.

## Acceptance criteria

- For RAID 5 and RAID 6 with no URE term, the solver matches the standard
  closed-form MTTDL within 1%.
- MTTDL increases monotonically with faster rebuilds, more parity, and lower
  AFR; property tests prove it over random parameters.
- Adding the URE term never increases MTTDL.
- RAID 5 with large drives shows the URE term dominating, as published
  analyses report.
- Every constant carries a source and an "estimate" label where it is one.

## Effort estimate with reasoning

XL. The code is a few hundred lines, but the result is only worth having if the
model is right and its limits are stated. That means careful derivation of the
chains for several schemes, numerical checks against literature, a defensible
treatment of correlated failure, and a second independent pass. Expect several
long reasoning sessions (500k to 1M tokens) and two to three days of
implementation and review.

## Risks

- False precision. Show ranges or orders of magnitude, not three significant
  figures.
- Vendor claims (for example durability "nines") may differ from the model;
  present the model as the twin's illustration, not Dell's figure.
- `twinkit/` is shared; follow its negative-test and mutation-test rules.

## Status history

- 2026-12-04: Proposed. Rebuilt from a scheduled run that could not save its
  files.
- 2026-12-06 00:00 ET check: **In progress** after John's `8a5be8a` on `add-ai-factory-twins`. Partly built: `PhysicsME5/backend/app/durability.py` and `MODEL.md` exist; still missing the shared `twinkit/durability.py`, the PowerScale protection explorer and cross-node erasure coding. Next step: lift ME5's `durability.py` into `twinkit/durability.py` with its tests, then build the PowerScale explorer on it.
- 2026-12-12 00:00 ET check: still **In progress**. John's `15ddf9c5` touches it but adds no files; still missing twinkit/durability.py, PowerScale app/protection.py and ProtectionPage.tsx. Next step: commit those files, then finish the rest.
- 2026-12-27: **In progress.** Built on HarneyHome: mirroring from 2x to 8x and neighborhoods, on a new PowerScale route. Still missing: the five-level text on the existing `/api/protection` route, which would change what it serves, and Dell's own neighborhood sizes (its page refused access, so 20 is an estimate). From HarneyHome's build reports; the code is not on GitHub.
- 2026-12-29: **Implemented.** Checked against the acceptance criteria: all
  five are met by `twinkit/durability.py` and its tests, and `/api/durability`
  prices mirrors, neighborhoods and outages that end. Dell's Info Hub page on
  neighborhoods now redirects to a landing page, so the sizes still rest on a
  Dell engineer's blog, as labelled. The five-level text on `/api/protection`
  (step 5) is decision 5 in `MERGE_SUMMARY.md` and was not taken.
