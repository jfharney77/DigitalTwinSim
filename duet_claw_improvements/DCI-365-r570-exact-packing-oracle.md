# DCI-365 An exact-packing check for DellPowerEdgeR570: a pattern search shows first-fit decreasing is already optimal in all 36 scenarios (the inference fleet on 800 W needs 6 servers where the volume bound says 4, because one 380 W service fills each 650 W budget), so pin it as a test oracle and show the volume bound beside the count, and a future fleet that makes FFD waste a server is caught

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** S
- **Added:** 2026-12-16

## Summary

DellPowerEdgeR570 packs a fleet of workloads onto as few R570s as it can
with first-fit decreasing (FFD) and records which resource opened each
server. Its README calls the packing "illustrative first-fit decreasing,
not a buyer's sizing tool". FFD is a heuristic: on some inputs it opens
more servers than necessary, and the twin's "binding constraint" story is
only as good as its server count.

For this run the twin's engine (`5f368ec`) was run on all 36 scenarios
(3 fleets × 4 processors × 3 power arrangements) and compared with an
exact search over server patterns (every combination of workload types
that fits one server in cores, memory, accelerator positions and watts,
then a memoised search for the fewest servers covering the fleet).
**FFD matched the optimum in all 36.** That is worth keeping true, not
just noting once.

## Findings (computed here)

| Fleet | Processor / power | FFD servers | Optimum | Volume bound |
|---|---|---|---|---|
| memory-heavy | E-core 144 or 96, any | 4 | 4 | 4 |
| memory-heavy | P-core 86, any | 3 | 3 | 3 |
| memory-heavy | P-core 64, any | 4 | 4 | 4 |
| core-heavy | E-core 144 / 96 / P-core 86 / 64 | 2 / 3 / 4 / 5 | same | same |
| inference | any processor, 800 W (1+0 or 1+1) | 6 | 6 | **4** |
| inference | any processor, 1500 W 1+1 | 2 | 2 | 2 |

The volume bound is the largest of ⌈total vCPUs / cores⌉, ⌈total GB /
memory ceiling⌉ and ⌈total watts / (supply rating − 150 W base)⌉. It is
tight everywhere except the inference fleet on 800 W, where each server has
650 W for workloads and two 380 W services need 760 W: one service per
server, six servers, though the watts add up to only 3.58 servers' worth.
That gap is not FFD's fault; it is indivisibility, and it is exactly the
lesson the twin's "opened by power" label is trying to teach.

## Motivation

- A test oracle turns "illustrative FFD" into "FFD, checked optimal on
  every shipped scenario", and fails loudly if a new fleet breaks that.
- Showing the volume bound next to the server count explains the inference
  case better than prose: "6 servers; the watts alone would need 4".

## Current state

- `DellPowerEdgeR570/backend/app/engine.py`: `core_limit`,
  `memory_limit`, `watt_limit`, `_empty_free` (subtracts `base_watts`),
  `packing_order` (largest dominant share first), `simulate`, `outcome`,
  `comparison`.
- `presets.py`: 3 fleets, 4 processors, 3 power arrangements, 36
  `SCENARIOS`; `BASE_WATTS = 150`.
- No test compares the packing with an optimum or a bound.

## Proposed design

- `DellPowerEdgeR570/backend/tests/exact_packing.py` (test helper, not app
  code): enumerate feasible patterns over the fleet's workload types, then
  a memoised minimum-cover search. Fleets have at most two workload types
  and 32 workloads, so it runs in well under a second per scenario.
- `test_packing_optimal.py`: for every scenario, `outcome(s).server_count
  == exact(s)`; a second test asserts the volume bound is ≤ the optimum,
  and pins the one scenario family where they differ (inference on 800 W:
  6 against 4).
- Optional, served: `volume_bound` on `Outcome`, shown in the comparison
  table as "watts alone would need N".

## Implementation steps

1. Add the exact-packing helper and the two tests.
2. Add `volume_bound` to `Outcome` (additive field) and to the comparison
   table in the frontend; leave the trace and golden file unchanged.
3. Note in the README's Invariants list that FFD is checked optimal on
   every shipped scenario.

## Acceptance criteria

- The new tests pass on the 36 shipped scenarios, and a negative test
  shows the oracle catches FFD's waste: a test-only scenario whose server
  offers 10 vCPUs (memory and watts ample) and whose workloads ask for
  6, 6, 5, 4, 3, 2, 2 and 2 vCPUs. FFD opens 4 servers (6+4, 6+3, 5+2+2,
  then a fourth for the last 2); the optimum is 3 (6+4, 6+2+2, 5+3+2),
  checked here by exhaustive search.
- Golden trace unchanged.

## Effort estimate

S (under 2 hours): a small search helper, two tests and one additive field.

## Risks

- A future fleet with many workload types makes pattern enumeration grow
  quickly; cap it and fall back to an integer-programming bound, or skip
  with a clear message, rather than letting the suite slow down.
- Do not present the optimum as Dell sizing guidance; the workloads remain
  the twin's illustrative ones.

## Status history

- 2026-12-16: Proposed (catalog run, 08:00 ET slot, started from the
  channel). The twin's engine and presets from `add-ai-factory-twins` at
  `5f368ec` were run unchanged in a scratch copy; the exact search and the
  bounds were computed here.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
