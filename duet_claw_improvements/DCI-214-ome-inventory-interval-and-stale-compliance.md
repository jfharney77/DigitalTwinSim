# DCI-214 How stale OpenManage Enterprise's compliance view is, in DellOpenManageEnterprise: with one out-of-band change per server every 90 days, a daily inventory leaves about 2.8 of 500 servers shown compliant while drifted (so the console is fully right only 6 % of the time), a weekly one leaves 19, and the best interval follows a square-root rule

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-11

## Summary

The OME twin already makes the right point on a small scale:
`devicesOutOfBaseline` is the console's stored inventory compared with
the baseline, and it falls to 0 one step after the servers are fixed,
when a fresh inventory is taken; `devicesActuallyDrifted` is the truth
beside it. The gap is the twin's "verify after, do not assume" lesson.
This item asks the fleet-scale version: between inventories, drift
arrives by itself (a firmware update applied by hand from the iDRAC, a
replaced part with older firmware, a rollback). How often must the
console take inventory for its compliance view to be trusted?

Model (rates and costs are labelled estimates):

- Out-of-band changes arrive at each server as a Poisson process at rate
  λ (default one per 90 days, λ = 1/2160 per hour).
- The console takes inventory every T hours. A change stays invisible
  until the next inventory.
- The fraction of time a server is shown compliant while drifted is
  f(T) = 1 − (1 − e^(−λT)) / (λT) ≈ λT/2.
- In a fleet of n, the expected number misreported is n f(T), and the
  chance the whole view is right at a random moment is about e^(−n f).
- Mean time from a change to the console seeing it is T/2.

| Inventory every | Misreported of 500 | View fully right | Mean time to see a change |
|---|---|---|---|
| 6 h | 0.69 | 50.0 % | 3 h |
| 24 h | 2.77 | 6.3 % | 12 h |
| 72 h | 8.24 | under 0.1 % | 36 h |
| 168 h | 18.95 | under 0.1 % | 84 h |
| 720 h | 74.8 | under 0.1 % | 360 h |

**The square-root rule.** If each inventory costs c console-hours per
server and each misreported server-hour costs w, the hourly cost is
n c / T + w n λ T / 2, minimised at **T\* = √(2c / (w λ))**, the same
shape as an economic order quantity. With c = 4 minutes (estimate):
T\* is 170 h at w = 0.01, 76 h at w = 0.05 and 38 h at w = 0.2. Doubling
the drift rate shortens the best interval by √2, not by half.

On the twin's own six servers, a daily inventory gives 0.03 expected
misreported servers and a weekly one 0.23: the six-server trace is too
small to show the problem, which is why the item adds a fleet view.

## Motivation

The twin's whole story ends with "verify after"; it never says how often
to verify when nobody has just changed anything. Operators set inventory
schedules by habit (nightly, weekly). The table turns that habit into a
number they can argue with, and the square-root rule tells them which
way to move when the fleet grows or change control loosens. DCI-150 (the
maintenance-window planner) plans the planned reboots; this item covers
the unplanned drift between them, so the two do not overlap.

## Current state

- `DellOpenManageEnterprise/backend/app/engine.py`: `_take_inventory`,
  the `reinventory` phase, `devicesOutOfBaseline` from the stored
  inventory and `devicesActuallyDrifted` from the installed firmware;
  six servers in three groups; OME 4.8 per the README.
- No rate of out-of-band change, no inventory schedule and no fleet size
  parameter anywhere in the twin.
- Not claimed here: how OME schedules inventory jobs or whether an iDRAC
  alert can trigger one. Step 1 reads the OME 4.x user's guide for both.

## Proposed design

- `backend/app/staleness.py` (pure): `misreported_fraction(lam, T)`,
  `fleet_view(n, lam, T)` returning expected misreported, probability the
  view is fully right and mean detection delay; `best_interval(c, w,
  lam)`; a `staleness_table(n, lam, intervals)`.
- A deterministic Monte Carlo check in tests (seed 214, 500 servers,
  one simulated year) that the closed form is within 5 % of simulated
  misreported server-hours.
- If OME supports alert-triggered inventory (step 1), a second policy:
  inventory on change, with detection delay equal to alert latency plus
  the inventory's own run time, shown as a row in the table.
- `/api/staleness?n=500&daysBetweenChanges=90&c=4&w=0.05` and a
  `StalenessPanel` beside the existing counters: the table, a slider for
  T, and the T\* marker.

## Implementation steps

1. Read the OME 4.x user's guide on inventory jobs, schedules and
   alert-based actions; record what is supported and cite it.
2. Write `staleness.py` with the closed forms and the table pinned
   (0.69, 2.77, 8.24, 18.95, 74.8 of 500; T\* 170, 76 and 38 h).
3. Add the seeded Monte Carlo check.
4. Endpoint and panel; the trace, its invariants and golden digest stay
   unchanged.

## Acceptance criteria

- The table above is reproduced to two decimals from the closed form.
- `best_interval` scales as λ^(−1/2) (test: four times λ halves T\*).
- The Monte Carlo agrees with the closed form within 5 %.
- Every rate and cost is labelled as the twin's estimate on the page.

## Effort estimate with reasoning

M: closed forms, one Monte Carlo test, one endpoint and one panel. About
4 to 5 hours, plus the user's-guide reading.

## Risks

- The drift rate is a guess and dominates the answer; the panel must let
  the reader set it and show the table move.
- Misreporting is not the same as harm. A drifted server is often fine;
  the cost w is the reader's to set, not the twin's to assert.

## Status history

- 2026-12-11: Proposed (08:00 ET slot). `DellOpenManageEnterprise`
  README and `engine.py` read on `add-ai-factory-twins` 5a22ed8; DCI-150
  read to avoid overlap. Tables from a deterministic scratch script.
  Second catalog item for DellOpenManageEnterprise.
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
