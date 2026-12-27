# DCI-215 Where the weeks go in DellPowerRack: the 72-hour factory test is the bottleneck (1.8 test bays per integration bay), one bay taking two racks a week queues each for about 9 days, longer than the test itself, a 10 % retest rate adds half again to that wait, and a second bay brings it to about 8 hours

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-11

## Summary

`DellPowerRack` follows three racks from order to production on an
illustrative clock: integration 40 h, end-to-end test 72 h (to 112 h),
transit 168 h (to 280 h) and 6.5 h on site, Dell's claim. That is 286.5 h,
about 12 days, for one rack with the factory to itself. The twin's
"honest cost" line already says the factory's test is the unique longest
stage. This item asks what that means when the factory is busy: how many
racks a week one test bay can take, and how long a rack waits for it.

Results from a scratch script (the twin's durations; arrival pattern and
retest figures are labelled estimates):

- **Bottleneck:** one integration bay finishes a rack every 40 h, one
  test bay every 72 h, so a line needs **1.8 test bays per integration
  bay** to keep up. One test bay takes at most 168 / 72 = **2.33 racks a
  week**.
- **Queue in front of the test** (orders arriving at random, test time
  fixed: an M/D/1 queue, W_q = ρ / (2μ(1 − ρ))):

| Orders a week | Test bay busy | Wait for the test | Order to production |
|---|---|---|---|
| 1.0 | 43 % | 27 h | 313.5 h |
| 1.5 | 64 % | 65 h | 351.3 h |
| 2.0 | 86 % | **216 h (9 days)** | 502.5 h |
| 2.2 | 94 % | 594 h (25 days) | 880.5 h |

- **Retests** (estimate: a failing rack takes 8 h to fix and 24 h to
  retest). The mean test grows only from 72 to 75.2 h at a 10 % failure
  rate, but the wait at two racks a week grows from 216 to **327 h**,
  because the queue reacts to both the extra load and the extra
  variability (Pollaczek–Khinchine). At 20 %: 563 h.
- **A second test bay** at two racks a week drops the wait to about
  **8 h** (Allen–Cunneen approximation for two servers with fixed
  service); at four racks a week, two bays wait about 100 h.

The lesson the twin can draw: moving integration into the factory moves
the waiting there too. Six and a half hours on site is real only while
the factory's test bays are not the queue.

## Motivation

The twin's argument is that integration is moved, not removed. A buyer's
lead time, though, is set by the busiest stage and its queue, not by the
sum of the stage times, and the twin's three-rack trace has no queue at
all (the racks travel together). This item adds the missing variable
without changing the trace. It is also a clean, small example of
utilisation against waiting time, which no twin in the repo shows: the
queueing items so far are network (DCI-038, DCI-148) and inference
batching (DCI-034, DCI-119). DCI-151 (the RackView's factory threads and
seals) is visual and does not overlap.

## Current state

- `DellPowerRack/backend/app/engine.py`: `_T_INTEGRATE = 40.0`,
  `_T_BURNIN = 112.0`, `_T_SHIP = 280.0`, site steps to 6.5 h; the README
  lists every duration except 6.5 h as illustrative.
- `connection_ledger` and the hero counter `inRackConnectionsMadeOnSite`
  are unaffected.
- Nothing in the twin models more than one order, a factory bay or a
  retest.

## Proposed design

- `backend/app/factory.py` (pure):
  - `stage_times()` read from the engine's constants, so the two never
    disagree;
  - `bays_needed(rate_per_week)` per stage: `ceil(rate × t / 168)`;
  - `wait_md1(rate, t)`, `wait_mg1(rate, mean, var)` (P–K) and
    `wait_mdc(rate, t, c)` (Erlang C × ½ for fixed service);
  - `retest_service(t, p, fix, retest)` returning mean and variance;
  - `lead_time(rate, bays, p)` = stages + waits.
- A seeded discrete-event check in tests (seed 215, 5,000 racks) that the
  formulas are within 5 % of simulated waits at ρ ≤ 0.9.
- `/api/factory?ratePerWeek=2&testBays=1&retestPct=10` and a
  `FactoryPanel` on the delivery page: a bar of the four stages plus the
  wait, drawn to scale, and a slider for orders a week.

## Implementation steps

1. Look for any Dell statement on PowerRack factory capacity, test
   duration or lead time (Dell blog, DCD, Techzine); if one exists, use
   it and cite it, else keep the twin's labels.
2. Write `factory.py` with the table pinned (27, 65, 216, 594 h; 327 h at
   10 % retest; about 8 h with two bays).
3. Add the discrete-event check.
4. Endpoint and panel; the trace, its ledger invariants and the golden
   digest stay unchanged.

## Acceptance criteria

- `bays_needed` gives 1 integration bay and 1 test bay at two racks a
  week (0.48 and 0.86 of a bay busy), and 1 and 2 at four racks a week
  (0.95 and 1.71).
- The M/D/1 table is reproduced to 0.1 h; the retest and two-bay figures
  to 2 %.
- The simulated check agrees within 5 % up to 90 % utilisation.
- Every duration, rate and retest figure is labelled as the twin's.

## Effort estimate with reasoning

M: three textbook queue formulas, a small simulation test, one endpoint
and one panel. About 4 to 6 hours.

## Risks

- Real factories smooth arrivals with order books, which lowers the wait
  well below M/D/1; the panel should offer "scheduled arrivals" (D/D/1,
  no wait below 100 %) beside "random arrivals" so the reader sees both
  ends.
- All durations are illustrative; the lesson is the shape (waiting
  explodes near full utilisation), not the days.

## Status history

- 2026-12-11: Proposed (08:00 ET slot). `DellPowerRack` README and
  `engine.py` read on `add-ai-factory-twins` 5a22ed8; DCI-151 read to
  avoid overlap. Tables from a deterministic scratch script. Second
  catalog item for DellPowerRack.
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
