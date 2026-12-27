# DCI-144 Holdover in DellPowerEdgeXR8720t: when the sled loses its time source, how long its sectors may stay on air, about 12 hours on an oven oscillator, about 20 minutes on a plain one, and weeks if SyncE survives

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-09

## Summary

The XR8720t twin's second lesson is "no sector goes on air before the
sled's clock is locked". Its catalog lists an optional timing module with
"an oven-controlled crystal oscillator rated for four or eight hours of
holdover", and says plainly: "The twin's trace does not model an outage."
The trace's `unsyncedSectors` is computed from `timing_locked` alone, so
the moment lock is lost the sectors would have to drop.

This item models what happens after the source is lost. The sled's time
error grows as

    x(t) = x₀ + y₀ · t + ½ · a · t² + y_T(t) · t,

where x₀ is the time error at the moment of loss, y₀ the residual
fractional frequency offset, a the oscillator's aging rate, and y_T the
offset a temperature change adds. The sectors may stay on air while
|x(t)| stays inside the budget; holdover time is the first t with
|x(t)| = B. Solving the quadratic:

    t_hold = (−y + √(y² + 2·a·(B − x₀))) / a,   y = y₀ + y_T.

B is 1.5 µs to a common reference, the end-application limit usually
quoted for TDD cells (ITU-T G.8271 accuracy level 4; 3GPP allows 3 µs
between neighbouring cells); the design pass must confirm both from the
documents. All oscillator figures below are estimates, labelled as such:

| Case | x₀ | y₀ | a (per day) | y_T | Holdover |
|---|---|---|---|---|---|
| OCXO, PTP and SyncE both lost | 0.3 µs | 1 × 10⁻¹¹ | 5 × 10⁻¹¹ | 0 | about 13.7 h |
| OCXO, cabinet warming 5 °C | 0.3 µs | 1 × 10⁻¹¹ | 5 × 10⁻¹¹ | 5 × 10⁻¹² | about 12.1 h |
| OCXO, PTP lost, SyncE kept | 0.3 µs | 1 × 10⁻¹² (held to the network) | 0 | 0 | about 333 h (two weeks) |
| Plain crystal (TCXO), both lost | 0.3 µs | 1 × 10⁻⁹ | 1 × 10⁻⁹ | 0 | about 20 min |
| TCXO, 20 °C swing | 0.3 µs | 1 × 10⁻⁹ | 1 × 10⁻⁹ | 1 × 10⁻⁹ | about 10 min |

Three lessons the twin then shows:

1. **The oscillator is the holdover.** Without the module, a sled that
   loses its source has minutes, not hours; the module turns a timing
   outage from "sectors drop" into "sectors stay up through the night".
2. **Frequency is most of the battle.** If SyncE still arrives (the PTP
   path failed but the physical layer did not), the sled keeps its
   frequency, y₀ collapses, a stops mattering, and holdover stretches
   from hours to weeks. That is why the sled locks SyncE first and PTP
   second, which the trace already shows at boot.
3. **Reading the rating backwards.** With a 1.2 µs margin and the aging
   estimate above, a 4-hour rating implies the residual frequency offset
   after lock, including temperature, stays under about 7.9 × 10⁻¹¹, and
   an 8-hour rating under about 3.3 × 10⁻¹¹. This is an inference from
   the model, labelled as such, not a Microchip or Dell figure.

## Motivation

- The twin names holdover and the module in its catalog and then stops;
  the outage is the one event a cell-site operator plans for, and the
  arithmetic is a closed form.
- It pairs with the existing hero counter: `unsyncedSectors` stays 0
  through the outage when holdover is long enough, and the twin can show
  the counterfactual sled without the module muting its sectors at about
  20 minutes.
- No item, `TWIN_IMPROVEMENTS.md` entry or `future_enhancements/` spec
  models holdover; the twin appears nowhere in the catalog.

## Current state

- `DellPowerEdgeXR8720t/backend/app/engine.py`: `unsynced_sectors(sectors_on_air,
  timing_locked)`; states carry `frequency_locked` and `timing_locked`;
  the long `cycle_cost` stage is the clock locking.
- `backend/app/catalog.py` option `holdover-module` (lines 524 to 540):
  "rated for four or eight hours of holdover, listed as not available at
  initial launch"; source is a reseller's copy of Dell's technical guide,
  as `anatomy.py` records.
- `README.md`: SyncE frequency lock precedes PTP phase lock.

## Proposed design

- New pure module `backend/app/holdover.py`:
  - `Oscillator` (name, `y0`, `aging_per_day`, `temp_coeff_per_c`,
    `source`), with two presets, `ocxo` and `tcxo`, every number an
    estimate with a range.
  - `time_error_s(t_s, x0_s, osc, delta_t_c, synce_kept)`: the formula
    above; with `synce_kept`, y₀ is the network's residual and a = 0.
  - `holdover_s(budget_s, x0_s, osc, delta_t_c, synce_kept)`: the closed
    form, with the a = 0 branch.
- Engine: a scenario `timing-loss` after `steady`: `ptp-lost` (SyncE
  kept), `synce-lost` (both gone), steps through hours with `cycle_cost`
  dwell, then `restored`. New fields: `time_error_ns`,
  `holdover_left_s`, `in_holdover` (bool), `oscillator`. Sectors stay on
  air while `time_error_ns < budget`; `unsynced_sectors` becomes "on air
  while outside budget", still 0 on every step by construction (the sled
  mutes before it would transmit out of budget).
- Counterfactual: the same outage on a `tcxo` sled, for the compare
  pattern (`twinkit/compare.py`), muting at about 20 minutes.

## Implementation steps

1. Confirm B from ITU-T G.8271 and 3GPP (TS 38.133 time alignment) and
   record both in `sources.json`; if only secondary sources are
   reachable, label B an estimate.
2. Write `holdover.py` with tests pinning the five table rows to 0.1 h
   and the two backwards-read offsets.
3. Add the scenario, fields and invariants (`time_error_ns` monotone in
   holdover, `holdover_left_s` non-increasing, `unsynced_sectors == 0`).
4. Counters and a small time-error gauge in `CellSiteCounters`; a tour
   step on lesson 2.

## Acceptance criteria

- The five table rows reproduce from `holdover.py` within 1 %.
- In `timing-loss` with the OCXO preset and SyncE kept, sectors stay on
  air for the whole outage; with both lost on the TCXO counterfactual
  they mute when `time_error_ns` reaches the budget.
- Every oscillator constant has a source string "estimate" and a range;
  the 4 h and 8 h ratings are quoted with their reseller-document source.

## Effort estimate

M (about 5 hours): one closed-form module, one scenario in an existing
engine, two counters. The care is in sourcing B and labelling estimates.

## Risks

- Oscillator figures vary widely by part and grade; the lesson is the
  shape (minutes, hours, weeks), which survives an order of magnitude
  either way. The sensitivity sweep (DCI-050) should include y₀ and a.
- Real holdover also depends on how well the loop learned the
  oscillator's drift before the loss (drift compensation); the model can
  add it later as a reduced y₀.

## Status history

- 2026-12-09: Proposed (00:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing holdover.py and scenarios.py. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
