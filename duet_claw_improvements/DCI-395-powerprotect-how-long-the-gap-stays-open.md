# DCI-395 How long DellPowerProtect's air gap has to stay open: the twin moves the first 25 TB copy in one hour, which needs about 56 Gb/s; on a 10 GbE replication link it is about 6.2 hours, while the twin's own daily growth (20 TB written, 1 TB kept) crosses in about 15 minutes, so the gap is open about 1 % of the day once the first copy is in (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-17

## Summary

The vault's protection comes from being unreachable most of the time.
How much of the time is set by one division: the unique data that has to
cross, over the replication link's useful rate. `DellPowerProtect`'s
trace opens the gap for one step and closes it an hour later, whatever
the link and whatever the data. This item puts the division in the
engine, so the `replicate` step's duration, the share of the day the
vault is exposed, and the largest daily change the window can carry all
come from stated inputs.

## The model

    T_open = U / (η · B) + T_setup
    exposure = T_open / P
    U_max(W) = η · B · (W − T_setup)

`U` unique (post-dedupe) bytes to send, `B` link rate, `η` useful
fraction of it (protocol and TCP overhead), `P` the sync period,
`W` the window an operator allows, `T_setup` the time to open, verify
and close (an estimate; default 5 min).

The twin's own numbers (`engine.py`, `add-ai-factory-twins` at
`5f368ec`):

- First copy: `storedTb` 25 at `replicate`, `elapsedHours` 720 → 721.
  One hour for 25 TB is `25e12 × 8 / 3,600 = 55.6 Gb/s` of useful rate.
- At 10 GbE, `η = 0.9` (**estimate**): `25e12 × 8 / 9e9 = 22,222 s =
  6.17 h`. At 25 GbE: 2.47 h. At 100 GbE: 0.62 h, so one hour is
  plausible only on a 100 GbE replication link.
- Daily: from `recover` to `restored` the twin goes from 500 TB logical,
  25 TB stored to 520 TB and 26 TB over 24 h (`elapsedHours` 744 → 768),
  so its own day adds 20 TB written and 1 TB kept. 1 TB at 10 GbE,
  `η = 0.9`: `889 s ≈ 14.8 min`; with 5 min setup, about 20 min, **1.4 %**
  of a 24 h period (1.0 % without setup).
- Largest daily unique change a 1 h window carries at 10 GbE:
  `0.9 × 10e9 × 3,300 s / 8 = 3.7 TB`; at the twin's 20 : 1 that is about
  74 TB of written data a day.

So the gap's openness is dominated by the first copy (hours) and by
rare large changes (a database reload, a migration), not by the daily
increment. That is the operational point to show: after a big change,
either the window grows or the vault copy falls behind, and the twin
can show both.

## Motivation

- PhysicsResilience treats a vault sync as instantaneous
  (`vault_sync_every_h` only), and DellPowerProtect gives it one fixed
  hour. Neither shows why vault links are sized, or that the first copy
  is the long exposure.
- It pairs with DCI-391's gap drawing: the gap's open time becomes a
  number on the map.

## Current state (`add-ai-factory-twins` at `5f368ec`)

- `DellPowerProtect/backend/app/models.py`: `LifecycleState` with
  `logical_tb`, `stored_tb`, `elapsed_hours`, `cycle_cost`; no link rate,
  no window, no exposure.
- `DellPowerProtect/backend/app/engine.py`: `replicate` at 721 h,
  `airgap` at 722 h, fixed.
- `PhysicsResilience/backend/app/models.py`: `vault_sync_every_h` (24
  default, 6 to 168); `engine.py` syncs at `t % vault_sync_every_h == 0`
  with no duration.

## Proposed design

- `backend/app/window.py` (pure): `open_hours(unique_tb, link_gbps,
  eta, setup_min)`, `exposure(open_h, period_h)`,
  `max_unique_tb(link_gbps, eta, window_h, setup_min)`, with every
  default labelled an estimate.
- Scenario fields (defaults chosen so the trace is unchanged:
  `replication_gbps` such that 25 TB takes one hour, i.e. 61.7 Gb/s at
  `η = 0.9`): `replication_gbps`, `eta`, `setup_min`,
  `daily_change_pct`.
- Trace: `replicate`'s `elapsedHours` from `open_hours`; new fields
  `gapOpenHours`, `exposurePct`, `uniqueTbSent`. A preset
  `ten-gig-vault` (10 GbE) shows the 6.2 h first copy, and a
  `big-change` preset adds one day with 10 % of the estate rewritten.
- Counters: "Gap open 6.2 h for the first copy, then 15 min a day".

## Implementation steps

1. Read the engine's steps and the twin's sources for anything Dell
   publishes on Cyber Recovery replication (link sizing, sync
   frequency); cite or mark estimates.
2. Write `window.py` with tests pinning 55.6 Gb/s, 6.17 / 2.47 / 0.62 h,
   889 s, 1.0 % and 1.4 %, 3.7 TB and 74 TB.
3. Add the opt-in fields with defaults that keep golden traces
   byte-identical; add the two presets.
4. Add the counter and, with DCI-391, the gap's open time on the map.

## Acceptance criteria

- Default trace byte-identical to today's.
- `ten-gig-vault` shows the first replicate step lasting about 6.2 h
  and the exposure line about 1 % for a normal day.
- `big-change` shows either a longer window or a copy that does not
  finish in the window, chosen by a field, never silently.

## Effort estimate

M (2 to 6 hours): a closed-form module with tests, opt-in fields, two
presets and a counter.

## Risks

- Real replication also deduplicates against what the vault already
  holds, and compresses; `U` is the post-dedupe figure the twin already
  has, so that is included, but the link's real `η` varies widely. The
  twin keeps `η` a visible estimate.
- Dell's Cyber Recovery product has its own policy controls; the twin
  must not present the formula as Dell's sizing method.

## Status history

- 2026-12-17: Proposed (catalog run, 08:00 ET slot, started from the
  channel). Trace figures read from `engine.py` on `5f368ec`;
  arithmetic by hand.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
