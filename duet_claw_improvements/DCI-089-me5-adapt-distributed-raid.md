# DCI-089 ADAPT distributed RAID in PhysicsME5: no hot spare, spare space on every drive, a rebuild that every drive works on, and why 16+2 rebuilds slower than 8+2

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-06

## Summary

The PowerVault ME5's answer to the multi-day rebuild window is ADAPT, a
distributed RAID: data and parity stripes of 8+2 or 16+2 are scattered
over a group of 12 to 128 drives, spare capacity is reserved on every
drive instead of on a hot spare, and a failed drive is rebuilt by all the
survivors at once, touching only stripes that hold user data. PhysicsME5
dwells on exactly that window ("a 20 TB spindle rebuild is measured in
days") and lists ADAPT as not modelled in its README, its `MODEL.md` "Not
built" list and DCI-046's notes.

This item adds `raid_level = "adapt"` with a stripe width, Dell's spare
rule, the quick-rebuild rule, and a rebuild rate that scales with the
number of drives instead of being capped by one spare's write speed. The
lesson the guided scenario draws: ADAPT's advantage grows with drive count
and with free space, an ME5012 gains little, and the wider 16+2 stripe
buys capacity at the price of a slower rebuild.

## Motivation

- It is the feature Dell markets against the problem the twin is about:
  Dell's best-practices paper calls it "Distributed RAID (ADAPT) software
  delivers faster drive re-build times", and its selection guidance
  (updated 10 September 2026) recommends it for "fastest rebuild times".
  A twin that teaches rebuild windows without it teaches the old answer.
- The arithmetic is short and exact once the twin's existing rebuild
  constant is read the right way, and it produces a non-obvious result
  (wider stripes rebuild slower) that sizing decisions turn on.
- It feeds DCI-008 (In progress): a shorter repair time is the μ in the
  durability chain, so ADAPT's effect on MTTDL comes for free once the
  window is right.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `PhysicsME5/backend/app/models.py`: `RaidLevel = Literal["1", "5", "6",
  "10"]`; `ArrayConfig.drive_count` `le=24`; `spares` 0 to 4 (global hot
  spares); `DRIVE_TB_OPTIONS = [2, 4, 8, 12, 16, 20]`; models ME5012 and
  ME5024 only (ME5084 "mentioned, not modeled").
- `PhysicsME5/backend/app/engine.py`: `capacity_ledger()` is the only
  place the capacity arithmetic lives (raw = usable + overhead + spare,
  asserted per tick); rebuild rate = `rebuild_mbps(drive_type) × (1 −
  rebuild_load_derate × host_util)`, with `hdd_rebuild_mbps` 50 and
  `ssd_rebuild_mbps` 200 (both estimates, "rate onto one spindle"); the
  rebuild window feeding durability is `drive_tb × 1000 / (rate × 3.6)`
  hours; `rebuild_read_set()` (DCI-046) lists which slots a rebuild reads.
- `PhysicsME5/backend/app/durability.py`: the parity and mirror chains
  with repair rate μ from that window.
- Preset `R6_CAPACITY`: ME5012, 12 × 20 TB 7.2k HDD, RAID 6, 1 spare:
  180 TB usable, and the `rebuild-20tb` guided scenario.

## What Dell publishes

From "Dell PowerVault ME5 Series Storage System Best Practices" (H19551,
initial release March 2023):

- "ADAPT comes with 2 different settings for the array width 8+2 or
  16+2"; "16+2 can only be selected with a minimum of 20 drives"; "for
  sequential performance, 16+2 will be faster than 8+2".
- "ADAPT is 12-128 drives per drive group."
- Spare capacity defaults to "the sum of the largest two disks in the
  ADAPT disk group"; "You cannot designate spares for ADAPT disk groups."
- "quick rebuild only rebuilds the data stripes that contain user data";
  unallocated stripes "are scrubbed in the background"; quick rebuild is
  ADAPT-only.
- All disks the same type and tier; capacities may differ by up to a
  factor of two.

Dell gives no rebuild-time figure. The rate below is the twin's own
estimate read per drive, and is labelled so.

## Proposed design

### Capacity

For n drives of capacity C in an ADAPT group of width k+2 (k = 8 or 16):

  spare = 2C (the two largest; equal drives here)
  usable = (n·C − 2C) · k/(k+2)
  overhead = raw − spare − usable

ME5012, 12 × 20 TB: 8+2 gives 160 TB usable (RAID 6 + 1 spare: 180 TB).
ME5024, 24 × 2 TB: 8+2 gives 35.2 TB, 16+2 gives 39.1 TB (RAID 6 + 1
spare: 42 TB). `capacity_ledger()` keeps the identity exact.

### Rebuild rate

Read `hdd_rebuild_mbps` as what one drive gives the rebuild (read or
write) under light load; for a traditional rebuild the binding drive is
the spare taking every write, so the window stays `C / b`, as today. In
ADAPT, rebuilding one lost chunk reads k surviving chunks of its stripe
and writes one chunk into spare space, k+1 chunk-I/Os, spread over the
n−1 survivors. So the group rebuilds at

  R_adapt = (n − 1) · b / (k + 1)

and the window is T = u·C / R_adapt, with u the allocated fraction
(quick rebuild). Ratio to the traditional window:

  T_trad / T_adapt = (n − 1) / ((k + 1) · u)

At b = 50 MB/s, C = 20 TB (traditional: 111.1 h unloaded):

| Group | R_adapt | u = 1 | u = 0.5 | speed-up at u = 1 |
|---|---|---|---|---|
| n = 12, 8+2 | 61.1 MB/s | 90.9 h | 45.5 h | 1.22× |
| n = 24, 8+2 | 127.8 MB/s | 43.5 h | 21.7 h | 2.56× |
| n = 24, 16+2 | 67.6 MB/s | 82.1 h | 41.1 h | 1.35× |

(n = 24 with 20 TB drives is arithmetic only; the twin's ME5024 takes
small-form drives, so the scenario uses 2 TB there: 11.1 h traditional,
4.35 h at 8+2, 8.2 h at 16+2, u = 1.) The host-load derate multiplies R
exactly as it multiplies today's rate. The degradation of host IOPS
during the rebuild is spread over n−1 drives instead of k+1, so
`rebuild_reserve_frac` becomes a per-drive share; that is a modelling
choice and is stated.

### Redundancy during the rebuild

ADAPT 8+2 and 16+2 tolerate two failures per stripe, like RAID 6. The
durability chain is `parity_chain(n, tolerance = 2)` with the new μ.
Because stripes are scattered, a second failure leaves only the stripes
that held both lost drives critical; the twin rebuilds those first in
reality, but Dell's paper does not say so, so the model does not claim it
and keeps the conservative whole-group chain. The README states this.

### Trace and drawing

- `raid_level` gains `"adapt"`; `ArrayConfig` gains `adapt_width:
  Literal[8, 16] = 8` and `allocated_pct` (default 100) on the workload.
- Validation: n ≥ 12; 16+2 needs n ≥ 20; `spares` must be 0 (Dell: no
  designated spares); one drive type.
- `rebuild_read_set()` returns every survivor for ADAPT, so DCI-046's
  fan-in drawing shows all drives reading and a dashed "spare space"
  ring on each instead of one target slot.
- Guided scenario `distributed-rebuild`: the same 2 TB failure on ME5024
  as RAID 6 with a hot spare and as ADAPT 8+2 (A/B compare), then 16+2.

## Implementation steps

1. Re-read H19551 and any newer ME5 or ME52 ADAPT document live for
   stripe width, the spare rule and quick rebuild; record the revision.
2. `capacity_ledger()` for ADAPT with the identity test; validator rules.
3. Rebuild rate and window in the engine and in `durability.py`'s repair
   time; tests that the three table rows are reproduced exactly from the
   constants, and that every existing guided scenario's trace is
   unchanged.
4. `rebuild_read_set()` for ADAPT; DCI-046 drawing update.
5. Guided scenario at three reading levels, explain entry, README and
   `MODEL.md` (remove ADAPT from "Not built").

## Acceptance criteria

- RAID 1/5/6/10 traces byte-identical.
- The capacity and rebuild tables above are pinned tests.
- 16+2 on fewer than 20 drives, ADAPT on fewer than 12, and ADAPT with a
  designated spare are rejected with Dell's sentence as the message.
- The UI labels the ADAPT rebuild hours as estimates and names the
  per-drive reading of the rate constant.

## Effort estimate with reasoning

L (1 to 2 days): capacity and rate are short formulas, but they touch the
capacity ledger, the rebuild loop, the durability coupling, DCI-046's
drawing and the validator, each with tests, plus a three-level scenario.

## Risks

- The per-drive reading of `hdd_rebuild_mbps` is a reinterpretation of an
  estimate; if a later calibration finds the spare write is not what binds
  a traditional rebuild, both formulas move together and the ratio is the
  robust part. The UI leads with the ratio.
- Real ADAPT rebuilds critical stripes first after a second failure; the
  model leaves that out because no cited Dell text describes it.
- The twin caps groups at 24 drives (no ME5084, no expansion enclosures);
  ADAPT's strongest case, wide groups, is shown only by the formula.

## Status history

- 2026-12-06: Proposed. `models.py`, `engine.py`, `durability.py`,
  `presets.py`, the README and `MODEL.md` read on `add-ai-factory-twins`
  at `8a5be8a`. Dell's H19551 best-practices paper and support article
  000426601 (last modified 2026-09-10) read for the ADAPT rules. Tables
  computed with a short script.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing twinkit/durability.py (the ADAPT MTTDL). Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
