# TI-079 DellPowerEdgeXE8812: with four-GPU domains, losing a board costs four GPUs and the other 35 domains carry on
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin states the bet against the XE9712 (small domains joined over the fabric) but
never shows what it buys. A failure scenario takes one board out under full load: GPUs
144 to 140, domains 36 to 35, rack load and coolant heat down by one board, air still 0.
Beside it, the price: a job written for the whole rack must restart from its checkpoint
on 140 GPUs or wait.

## Current state
`DellPowerEdgeXE8812/backend/app/engine.py` serves one trace, `off` to `steady`, with
`gpus_in_domain` 0 or 4 and `domains_fused` 0 or 36. There is no scenarios module and no
`?scenario=`. The XE9712 twin has a coolant-fault scenario where one tray ends the
72-GPU domain. `catalog.py` mentions dry-break quick disconnects for service.

## Proposed design
Add `scenarios.py` with `board-leak`: the nominal steps to `steady`, then `leak` (a
sensor trips on one drawn board), `boardoff` (its power is cut; `domains_fused` 35),
`service` (the tray is unseated through its dry-break couplings), `reverify` (the one
branch is leak and flow checked before power), `rejoin`. Load is computed from `_FULL` x
35 with `heat_ledger`, so the identity holds by construction. Add `gpusAvailable` to the
state, defaulted so the happy path serializes unchanged. A comparison line states the
XE9712 scenario's figure (domain 72 to 0) with a link, without importing its engine. Do
not claim hot service or a job scheduler's behaviour.

## Implementation steps
1. Read Dell's and NVIDIA's service material for whether one NVL4 tray can be removed
   with the rack energised; if unstated, label the step the twin's reading.
2. Add the scenario, `failed_regions`, `#scenario=board-leak`, and tests.
3. Leveled copy at levels 1 to 5; smoke route.

## Acceptance criteria
- During the outage IT load is 35 x 8,330 = 291,550 W (from 299,880 W), and `liquidWatts
  == itWatts`, `airWatts == 0`, `fansInstalled == 0`.
- `domainsFused` is 35 and `gpusAvailable` 140; every other domain still reads 4.
- Flow is non-zero on every loaded step; the failed board draws nothing until its branch
  is reverified.
- Unknown scenario id returns 404.
- The default trace is byte-identical.

## Sources to confirm
To confirm: tray-level serviceability, leak response, and whether this product ships a
per-tray shut-off (the product is announced, not shipping). All times and watts are
estimates.

## Risks
Readers may conclude NVL4 beats NVL72. The closing step must say the trade: jobs needing
more than four GPUs' memory in one domain are what the larger rack is for.
