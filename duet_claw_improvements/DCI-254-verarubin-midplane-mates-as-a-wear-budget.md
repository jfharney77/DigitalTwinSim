# DCI-254 The midplane's mates as a wear budget in NvidiaVeraRubinNVL72: the trace already counts 12 mating actions for 10 joins, so give each connector a rated cycle count and the tray a habit; failures alone spend a few cycles per slot in a lifetime, but reseating a bay to troubleshoot once a week spends a 200-cycle rating in under four years (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-12

## Summary

The Vera Rubin NVL72 twin's idea is that the compute tray has no internal
cables: every module blind-mates to a printed circuit midplane, and the
engine keeps a ledger of joins. It already counts *mating actions*, not
just joins in place: `mates_made_total` reaches 10 after assembly and 12
after the one front-bay swap (each bay swap is an IO mate and a liquid
mate), while `internal_mates` returns to 10.

That counter is the start of a durability lesson the twin does not draw
yet. A cable can be replaced when its connector wears; a midplane
connector is part of the assembly. Every connector has a rated number of
mating cycles. So the question becomes: does normal service come close
to it, and which habit would?

Per bay slot, cycles per year = (module replacements) + (reseats). With
a rating N (estimate 200 cycles for a high-speed board connector, to be
confirmed from NVIDIA's MGX documents or the connector maker's sheet):

| Habit (per slot) | Cycles per year | Years to N = 200 |
|---|---|---|
| Replacements only, 5 % a year (estimate) | 0.05 | about 4,000 |
| Replacements plus one reseat a year | 1.05 | about 190 |
| Reseat monthly to troubleshoot | 12.05 | about 16.6 |
| Reseat weekly to troubleshoot | 52.05 | about 3.8 |

Each row spends the IO mate and the liquid mate together, so the
liquid quick-disconnect needs its own rating (often specified separately,
and possibly lower); the binding connector is whichever rating runs out
first. The lesson: the cable-free tray turns a cable you can swap into a
cycle budget you should not spend on habit, and the twin can show it with
one counter.

## Motivation

- It uses a number the engine already computes and gives it meaning.
- It is a durability question an operator can act on (fix the
  troubleshooting runbook, not the hardware).
- It balances the twin's message: blind-mating removes cabling errors,
  and its cost is a shared connector with a finite life.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `NvidiaVeraRubinNVL72/backend/app/engine.py`: `AssembleState` has
  `mated`, `internal_mates`, `mates_made_total` and `edge_mates`;
  `tray_ledger` counts cables per design (`midplane` 0, `cabled` 10 cables
  and 10 hoses); phases `kit`, `midplane`, `compute`, `frontbays`, `test`,
  `insert`, `fabric`, `run`, `fault`, `service`, `returned`.
- Running `simulate()` there: internal mates 0, 0, 4, 10, 10, 10, 10, 10,
  10, 8, 10; mating actions 0, 0, 4, 10, 10, 10, 10, 10, 10, 10, 12; edge
  mates 4 from `insert` on.
- No rating, wear or per-connection cycle count anywhere.

## Proposed design

1. **`backend/app/wear.py` (pure):** `cycles_by_connection(trace)` from
   the existing mate events; `RatedCycles(io, liquid, edge)` with each
   value tagged `source` or `estimate`; `years_to_budget(rate_per_year,
   rated, used)`; a `Habit(replacements_per_year, reseats_per_year)`.
2. **Trace fields:** `cyclesUsedMax` (the most-cycled connection) and
   `cyclesRated`, so the `service` and `returned` steps show the swapped
   slot at 2 of N (factory mate plus one swap) and every other slot at 1.
3. **A habit table** under the trace (the four rows above, computed), and
   a picker for reseats per year that moves the "years to budget" figure.
4. **Copy:** "a rating is a tested minimum, not a cliff"; the twin shows
   budget spent, not a failure date.

## Implementation steps

1. Read NVIDIA's MGX specification at OCP (section 5.5 and any connector
   annex) for the midplane connector and quick-disconnect types; look up
   their mating-cycle ratings; record in `sources.json` or keep the
   estimates and say so.
2. Write `wear.py` with tests: cycles per connection match the ledger's
   events (12 total; the swapped slot's two connections at 2); years
   monotonic in habit; the table reproduced.
3. Add the two fields and the table; re-pin the golden for the new
   fields only.
4. Tour beat after the bay swap: "every pull is spent from a budget".

## Acceptance criteria

- The new counters derive from the existing mate events; nothing is typed
  per step.
- The default trace's existing fields are unchanged.
- Ratings show their source or an estimate tag, on the page and in the
  API.

## Effort estimate with reasoning

M (about 4 to 5 hours): a small pure module over events the engine
already emits, one table and a picker; the main uncertainty is finding
published ratings.

## Risks

- Ratings may not be published for the specific connectors; the twin
  then rests on estimates and must say so prominently.
- Real wear depends on alignment and cleanliness, not only count; the
  copy should present the budget as a guide.
- Replacement rates are estimates; the lesson is driven by the reseat
  habit, which dominates by two orders of magnitude.

## Status history

- 2026-12-12: Proposed (16:00 ET slot). Ledger fields and per-step
  counts read from, and run on, `NvidiaVeraRubinNVL72` at
  `add-ai-factory-twins` (`5f368ec`); the 200-cycle rating and the 5 %
  replacement rate are estimates; the table is this item's arithmetic.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
