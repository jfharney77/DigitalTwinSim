# DCI-314 How fast DellPowerStoreElite's live rebalance may copy: the 85 % service floor becomes a cap on the copy's share of the prior array (15 %, whatever the hosts' queue depth), and with that cap 300 TB of reduced data takes about 44 hours, not the trace's 5.8 (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-14

## Summary

DellPowerStoreElite's trace moves an estate from a prior-generation
PowerStore onto the Elite while hosts keep working. It states a design
rule, `SERVICE_FLOOR_PCT = 85` ("the rebalance may tax service, never stop
it"), and a copy window on its own clock, `_COPY_START_S = 720` to
`_COPY_END_S = 21600` (5.8 hours), with served IOPS at 230k and 245k
during the copy against a 250k baseline. Nothing connects the three: how
fast the copy runs, how much it taxes the hosts, and how long it takes are
each set by hand.

This item adds the missing law. Model the prior array as one shared
server of capacity `μ` (IOPS-equivalents) serving hosts that keep `Q` I/Os
outstanding (so served IOPS is `Q / R`, with response time `R = S / (1 −
ρ)`), while the copy takes a fixed share `u` of the array. Solving the two
together gives

`X = Q (μ − k c) / (1 + Q)`, so `X / X0 = 1 − u` with `u = k c / μ`,

where `c` is the copy rate (MB/s) and `k` its cost in IOPS-equivalents per
MB/s. Two results follow:

1. **The floor is a share, not a rate.** Served IOPS at 85 % of baseline
   means the copy may take at most 15 % of the prior array, whatever `Q`
   is. The trace's own figures read as shares: 230k is 8 %, 245k is 2 %.
2. **The share sets the hours.** With estimated `μ = 400k` and `k = 32`
   (a streamed MB costing as much as 32 random 8 KiB reads), the cap allows
   about 1.9 GB/s. If the 1,200 TB effective estate (`effective_tb` on the
   prior steps) moves as reduced data at an estimated 4 : 1, that is 300
   TB: **about 44 hours** at the cap, and about 83 hours at the trace's own
   8 % dip. Copying it in the trace's 5.8 hours needs about 14.4 GB/s,
   which would be 115 % of the array, so the window and the dip cannot
   both hold under these estimates.

## Motivation

- The twin's whole claim is "modernization without migration downtime";
  its honest cost is time. A reader should see the trade: a gentler copy
  keeps hosts faster and takes longer.
- `SERVICE_FLOOR_PCT` is already a tested rule; deriving the copy rate
  from it makes the floor do work instead of being a line on a chart.
- DCI-160 (In progress) draws the bays filling at a constant rate across
  the window and says that rate is an assumption; this item supplies the
  rate that assumption should be.

## Current state

On `add-ai-factory-twins` (head `5f368ec`):

- `DellPowerStoreElite/backend/app/engine.py`: `_BASE_IOPS = 250`
  (thousands), `SERVICE_FLOOR_PCT = 85`, `_COPY_START_S = 720`,
  `_COPY_END_S = 21600`, `_moved_pct(elapsed_s)` (constant-rate share,
  "an assumption of the drawing"), nine steps with `iops_thousands`
  250 → 230 (step 6, 14,400 s) → 245 (step 7, 21,600 s) → 760 after
  cutover, `effective_tb` 1,200 before the join and 7,000 after.
- `backend/tests/`: the floor test (IOPS ≥ 85 % of baseline on every
  step) and `downtime_seconds == 0`.
- DCI-160 (In progress, partly in `15ddf9c5`) adds `dataOnElitePct` from
  `_moved_pct` and draws the bay fills.
- No item models the copy's pace; DCI-008 and DCI-114 are durability and
  rebuild models for other twins.

## Proposed design

### Model

`backend/app/pace.py` (pure, unit-checked with `twinkit.units`):

- `served_share(u) = 1 − u` and `max_copy_share(floor_pct) = 1 −
  floor_pct / 100`.
- `copy_rate_mb_s(u, capacity_iops, cost_per_mb_s) = u · μ / k`.
- `copy_hours(tb, reduction, u, ...) = (tb / reduction) · 10⁶ / c / 3600`.
- `window_check(tb, reduction, window_s, ...)` returns the share the
  window would need and whether it exceeds the floor's cap.

Constants, each with `source` and `estimated`: `μ = 400k` IOPS-equivalents
for the prior array (estimate, to be replaced from Dell's PowerStore
performance figures for the named prior model), `k = 32` (estimate), data
reduction 4 : 1 for the moved bytes (estimate; Dell's 4 : 1 guarantee
figure for prior PowerStore and the Elite's 6 : 1 guarantee are the
sources to check), and whether the copy moves reduced or rehydrated data
(to be settled from Dell's documentation of mixed-generation volume
migration).

### Data model

- `JoinRequest` (new, optional): `copy_share_pct` (1 to 15, default the
  value that reproduces today's trace), `estate_tb`, `reduction`.
- `JoinResponse` gains `pace: {copyShare, copyRateMBs, copyHours,
  windowNeedsShare, windowFits}`.
- With no request the trace and every golden stay byte-identical; with a
  request, `iops_thousands` on the rebalance steps becomes
  `250 · (1 − u)` and the window's end moves to `720 + copy_hours · 3600`.

### View

`JoinControls` gains a "copy priority" slider capped at the floor; the
counters show hours to cutover beside IOPS during the copy.

## Implementation steps

1. Find Dell's documentation for PowerStore mixed-generation clustering
   and volume migration (what moves: reduced or rehydrated data; any
   throttle setting it exposes) and a performance figure for the prior
   array model the twin names.
2. Write `pace.py` with tests: the floor gives a 15 % cap for any `Q`
   (property test over `Q` from 1 to 256); the table below pinned.
3. Add the optional request, the response block and the slider, with
   today's goldens unchanged when no request is given.
4. Correct the README's "hours" wording if step 1 confirms the window
   cannot hold, and tell DCI-160 to read its fill rate from `pace`.

| Copy share | Host IOPS | Copy rate | 300 TB | 1,200 TB |
|---|---|---|---|---|
| 2 % | 245k | 250 MB/s | 333 h | 1,333 h |
| 8 % | 230k | 1,000 MB/s | 83 h | 333 h |
| 15 % (cap) | 212.5k | 1,875 MB/s | 44 h | 178 h |

## Acceptance criteria

- `max_copy_share(85) == 0.15` and the served share is independent of `Q`
  (property test).
- The table above is reproduced exactly from the stated constants.
- With no request, every existing golden and test passes unchanged.
- `window_check` on today's numbers reports the needed share (115 % under
  the estimates) and `windowFits = false`, and the README says what that
  means.

## Effort estimate

M (about 4 hours): one pure module with a closed form and a property test,
an optional request and response block, and one slider. The sourcing in
step 1 decides whether the README needs correcting.

## Risks

- `μ`, `k` and the reduction ratio are estimates and move the hours by
  large factors; the result to keep is the structure (floor → share →
  hours), and the copy shows its constants.
- A real array may throttle the copy by latency, not by share; the
  shared-server model treats both as one. Said in the copy.
- If Dell's migration moves only metadata for some volume types, the bytes
  moved are much smaller; step 1 settles it.

## Status history

- 2026-12-14: Proposed (catalog run, sixty-third batch). Trace figures
  read from `engine.py` on `5f368ec`; the table computed from the closed
  form with estimated constants.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
