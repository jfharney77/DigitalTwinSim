# DCI-330 What LPCAMM2's speed costs against what its upgrade saves, in DellProPrecision5: 8533 MT/s is at most 11.1 % slower than the XPS 14's soldered 9600, and 14.3 % faster than that laptop's soldered 16 GB at 7467, while the 24 GB the twin pages to the SSD makes each pass over the working set roughly 80 to 140 times slower (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-15

## Summary

DellProPrecision5 states the honest cost of its module in words: "8533
MT/s, below the 9600 MT/s the XPS 14 twin's soldered memory reaches",
and its first step says the 40 GB working set on a 16 GB module is
"capacity-bound, not speed-bound". Neither claim has a number. This
item adds the two numbers that settle the trade, with one bound each:

- **Speed.** Peak bandwidth scales with the transfer rate on the same bus,
  so the module's cost is at most `1 − 8533 / 9600 = 11.1 %`, reached
  only by work that waits on memory all the time (for example a local
  language model producing tokens). Work that is memory-bound for a share
  `m` of its time slows by at most `m × 11.1 %`.
- **Capacity.** With 16 GB installed and 40 GB needed, 24 GB lives on the
  SSD. A pass over the working set reads 24 GB (best case) to 40 GB
  (least-recently-used order, worst case) from the drive at page-fault
  rates instead of from memory.

With a 128-bit memory bus (to be confirmed on Intel's Core Ultra
Series 3 reference guide in step 1), peak bandwidth is 136.5 GB/s at
8533 against 153.6 GB/s at 9600 and 119.5 GB/s at 7467. Reading 40 GB
from memory takes about 0.29 s; reading 24 to 40 GB through page faults
at an assumed 1 GB/s takes 24 to 40 s, about 80 to 140 times longer.

And a twist the twin should say out loud: the XPS 14 twin's own figures
give its 16 GB configuration 7467 MT/s. At 16 GB the module is
**14.3 % faster** than its soldered peer; at 32 and 64 GB it is 11.1 %
slower.

## Motivation

- The twin's lesson (the memory comes out, the mainboard stays) is
  half of a purchase decision. The other half is what the slower module
  costs, and the honest answer is "very little next to running short".
- The bounds are exact ratios from the twin's own constants; only the
  SSD rate and the bus width need a source.
- It is distinct from DCI-176 (the BoardView repair visual, Approved).

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellProPrecision5/backend/app/anatomy.py`: `MODULE_SIZES_GB = (16,
  32, 64)`, `MEMORY_SPEED_MTPS = 8533`.
- `DellProPrecision5/backend/app/engine.py`: `WORKING_SET_GB = 40`
  (illustrative), `SOLDERED_PEER_MTPS = 9600`, `paged_gb(usable)`, and
  `UpgradeState.paged_to_disk_gb` (24 before, 0 after); no bandwidth or
  time figure anywhere.
- `DellXPS14/backend/app/anatomy.py`: soldered LPDDR5X "16 GB at
  7467 MT/s base, 32 or 64 GB at up to 9600 MT/s (Dell, via Windows
  Central)".
- `git grep -E "GB/s|bandwidth"` in the twin finds nothing.

## Proposed design

### Model (`DellProPrecision5/backend/app/memspeed.py`, pure)

- `BUS_BITS = 128` (source in step 1), `peak_gb_s(mtps) = mtps × BUS_BITS / 8 / 1000`.
- `speed_penalty(mtps, ref_mtps) = 1 − mtps / ref_mtps`.
- `slowdown(m, mtps, ref)`: `1 + m × (ref / mtps − 1)` as a bound for a
  job that is memory-bound for share `m` (Amdahl on the memory part).
  Rows for `m` = 0.05 (compiling, estimate), 0.3 (CAD regeneration,
  estimate), 1.0 (token generation).
- `pass_seconds(working_gb, resident_gb, mtps, ssd_gb_s, policy)`: memory
  part at `peak_gb_s`, paged part at `ssd_gb_s` (1.0 GB/s, an estimate
  for 4 KiB faults at low queue depth), with `policy` "best" (24 GB from
  the drive) or "lru" (all 40 GB, the cyclic-access worst case).

### Trace

- `UpgradeState` gains optional `memory_bandwidth_gb_s` (136.5 at work, 0
  while off) and `pass_seconds` (24.0 to 40.0 before, 0.29 after), so the
  upgrade's payoff is a number on the counters.
- A counterfactual block, in the shape of the twin's existing
  `cf_*` fields: the same 40 GB pass on soldered 16 GB at 7467
  (paging, 24 to 40 s), soldered 64 GB at 9600 (0.26 s), and this
  module at 64 GB (0.29 s).
- Text at every level: "the speed you give up is at most 11 %; the
  speed you gain by not paging is about a hundredfold".

## Implementation steps

1. Read Intel's Core Ultra Series 3 reference guide for the memory bus
   width and LPDDR5X rates; read one current PCIe Gen 4 or Gen 5 SSD's
   4 KiB random-read figure at queue depth 1 to 4 for the paging rate.
2. Write `memspeed.py` with tests: penalty 0.1111 for 8533 against 9600
   and −0.1428 against 7467 (the module is faster); `slowdown` is 1 at
   `m = 0` and the full ratio at `m = 1`; `pass_seconds` monotone in
   the paged share, with the "best" policy never slower than "lru".
3. Add the optional fields and the counterfactual block; regenerate the golden
   with a digest note.
4. Update the README's honest-limits paragraph and the step text; run
   tests, build and smoke.

## Acceptance criteria

- The two ratios (−11.1 % against 9600, +14.3 % against 7467) come from
  the twins' own constants, and a test reads `DellXPS14`'s figures by
  value with a comment naming the file, not by import (twins stay
  independent).
- Every absolute figure names its source or says "estimate".
- The default trace changes only by the new optional fields.

## Effort estimate

M, about 3 to 4 hours: the model and tests (1.5 h), trace fields,
counterfactual block and golden (1 h), text and README (1 h). Short because the
ratios are exact; the sourcing in step 1 is the only open part.

## Risks

- Peak bandwidth is not achieved bandwidth; both configurations reach a
  similar fraction of peak, so the ratio holds better than the absolute
  GB/s. The text uses the ratio first.
- Paging speed varies by an order of magnitude with access pattern and
  drive; the 80 to 140 times range is wide on purpose, and even a ten
  times faster drive leaves paging an order of magnitude behind memory.
- If Intel's guide shows a different bus width, only the GB/s figures
  change.

## Status history

- 2026-12-15: Proposed (catalog run, 04:00 ET slot). Ratios from
  `MEMORY_SPEED_MTPS`, `SOLDERED_PEER_MTPS` and DellXPS14's 7467 MT/s on
  `add-ai-factory-twins` (`5f368ec`); bandwidths assume a 128-bit bus and
  the paging rate is an estimate.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
