# TI-108 DellPowerEdgeR7615: with one DIMM per channel, a failed module costs capacity, a channel, and possibly its partner

- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin shows twelve DIMMs on twelve channels. There is no spare slot and no second DIMM on a channel, so one failure changes the
interleave. An operator deciding whether to pull the bad module now or wait for a part needs to see both.

## Current state
`DellPowerEdgeR7615/backend/app/rules.py`: `peak_gbs(mts, channels=12)` and a fixed twelve-channel build; `engine.py` has eight steps about
speed labels and GPU rules. No population below twelve exists, and nothing fails.

## Proposed design
Engine: `allowed_counts` from Dell's population rules and `evaluate_population(count, dimm_gb)`. A scenario `dimm-fails`:
twelve x 64 GB; one module reports uncorrectable errors and is mapped out; the service step removes it; if eleven is not an allowed count,
the partner slot is emptied too; the part arrives and twelve are restored.
If 10 is the next allowed count below 12 (as Dell's R6715 rules have it, to be confirmed here): 768 GB and 460.8 GB/s become 640 GB and
384.0 GB/s, 16.7 % less bandwidth and 128 GB less, for one failed 64 GB module.
Counters: capacity, populated channels, peak bandwidth, modules removed that were healthy.
API: `GET /api/assemble?scenario=dimm-fails`; default unchanged. UI: the slot strip with the failed module hatched and the pulled partner
outlined.

## Implementation steps
1. Read the R7615 "General memory module installation guidelines" for allowed counts, order, and what is said about unbalanced builds.
2. Add the rule as a named `Rule` with its sentence; implement the scenario from it only.
3. Routes, picker, digest, smoke entry, prose at five levels.

## Acceptance criteria
- Default digest and tour unchanged.
- Every population in the scenario is an allowed count, or is flagged as not allowed with Dell's sentence.
- `bandwidth == channels x mts x 8 / 1000` on every step.
- Healthy modules removed equals allowed-count shortfall minus one.
- The last step equals the first in capacity and bandwidth.

## Sources to confirm
- Dell R7615 ISM population guidelines: not read for this spec; the 10-DIMM figure is carried over from the R6715's and may not hold.
  Also what the BIOS does with a mapped-out module before anyone opens the lid.
- Error behaviour and timings are estimates.

## Risks
- Running with eleven may be permitted with a performance warning; then the scenario shows the choice, not a forced removal.
- Do not claim a bandwidth for an unbalanced build: Dell publishes none. Show the ceiling as "not published".
