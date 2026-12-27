# DCI-285 Where a DellVxRail rolling upgrade's hours go: each host empties by vMotion (memory ÷ the link's spare rate), reboots and lets vSAN catch up, so on 25 GbE a four-node cluster takes about 83 minutes and the reboot is about 72 % of it, and a 100 GbE vMotion network saves only about 9 minutes

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-13

## Summary

The DellVxRail twin's trace is the cluster's first run, and its copy
promises that VxRail Manager "owns lifecycle upgrades" and that virtual
machines "can be moved live between nodes with vMotion". It never says
how long an upgrade takes or what sets that time. DCI-129 asks how full
the cluster may be before a host can leave; this item asks how long each
host is gone, and why.

A rolling upgrade repeats four stages for each host in turn:

1. **Evacuate:** vMotion copies the host's used memory `R` to the
   others. Pre-copy rounds resend pages the guests dirty while copying,
   so the bytes moved are `R / (1 − ρ)` with `ρ = d / b`, the dirty
   rate over the link's usable rate. If `ρ ≥ 1` the copy never
   converges and the VM must be stunned.
2. **Update and reboot:** firmware and ESXi, with the server's own
   power-on and memory training (DCI-260 puts the R770's at 45 to 120 s).
3. **Resync:** vSAN copies the writes the host's components missed.
4. **Checks:** pre-checks and leaving maintenance mode.

## Motivation

- The intuitive fix for a slow upgrade is a faster network. The model
  shows that the evacuation is the only network-bound stage and is the
  smaller one: the reboot sets the window.
- Memory per host is the term that grows with consolidation: doubling
  RAM doubles the evacuation, so fewer, larger hosts make each host's
  turn longer even as there are fewer turns.
- It gives the twin a first day-2 number, complementing
  `TWIN_IMPROVEMENTS.md`'s node-add trace (which is about the version
  check on expansion, not the upgrade's duration).

## Current state

- `DellVxRail/backend/app/engine.py`: first-run trace (nodes boot,
  primary elected, vSAN formed); text about vMotion and upgrades only.
- `DellVxRail/backend/app/catalog.py`, `usecases.py`: lifecycle copy.
- DCI-129 (In progress, partly in `15ddf9c5`): the drain line; its
  `maintenance.py` is among the missing files.
- No memory, vMotion rate, reboot time or resync figures.

## Proposed design

### Numbers (scratch script, every constant an estimate)

Defaults: four nodes; 512 GB RAM a host at 70 % used (358 GB);
usable vMotion rate 80 % of line rate; guests dirtying 0.5 GB/s while
copied; update and reboot 15 min; 60 s more away before resync starts;
50 MB/s of writes landing on the absent host's components, resynced at
1 GB/s; 2 min of checks per host.

| vMotion link | RAM used | ρ | Evacuate |
|---|---|---|---|
| 10 GbE | 358 GB | 0.50 | 11.9 min |
| 10 GbE | 716 GB | 0.50 | 23.9 min |
| 25 GbE | 358 GB | 0.20 | 3.0 min |
| 25 GbE | 716 GB | 0.20 | 6.0 min |
| 100 GbE | 358 GB | 0.05 | 0.6 min |
| 100 GbE | 716 GB | 0.05 | 1.3 min |

| Case | Per host | Four hosts | Reboot share |
|---|---|---|---|
| 25 GbE, 358 GB | 20.8 min | 83.1 min | 72 % |
| 100 GbE, 358 GB | 18.4 min | 73.7 min | 81 % |
| 25 GbE, 716 GB | 23.8 min | 95.1 min | 63 % |

At 10 GbE with the same dirty rate `ρ` is 0.5 and the evacuation
quadruples; a guest dirtying 1.0 GB/s on 10 GbE (`ρ` = 1.0) never
converges.

### Twin changes

- `DellVxRail/backend/app/upgrade.py`: pure `host_turn(ram_gb,
  link_gbps, dirty_gb_s, reboot_s, write_mb_s, resync_gb_s, checks_s)`
  returning the four stage times and `converges`; `cluster_upgrade(n,
  …)` returning the total and each stage's share.
- `GET /api/upgrade` with the defaults and the two tables.
- An "Upgrade" page or panel: one stacked bar per host on a shared time
  axis (evacuate, reboot, resync, checks), with sliders for link speed,
  RAM used and dirty rate; a warning when `ρ ≥ 1`.

## Implementation steps

1. Read Broadcom's vMotion and vSAN resync documentation for the
   pre-copy behaviour and any published rates; record sources. Keep
   every rate an estimate unless a page gives it.
2. Write `upgrade.py` and tests pinning both tables.
3. Add the endpoint and panel; link the reboot stage to DCI-260's
   memory-training model if built.
4. Add a lab: "Will 100 GbE halve the upgrade window?" (answer: no,
   about 11 % shorter with these defaults).

## Acceptance criteria

- Tests reproduce 3.0 min evacuation at 25 GbE and 358 GB, 83.1 min for
  four hosts and the 72 % reboot share, and `converges` false at
  `ρ` = 1.
- The first-run golden trace is unchanged.
- Every rate in the panel is marked as an estimate or cites a source.

## Effort estimate with reasoning

M (about 4 to 6 hours): one pure module with tests, one endpoint, one
panel of stacked bars, and the reading for the pre-copy model.

## Risks

- Real upgrades add steps (VxRail Manager's own update, witness hosts,
  firmware that needs two reboots); the model is a floor, and the copy
  must say so.
- Dirty rates vary enormously by workload; the slider must cover the
  non-converging region so the lesson about `ρ` is visible.
- vSAN resync depends on what changed while the host was away; the
  constant write rate is a simplification.

## Status history

- 2026-12-13: Proposed (16:00 ET slot). `engine.py`, `catalog.py` and
  `README.md` read on `add-ai-factory-twins` `5f368ec`; figures from a
  scratch script, all estimates.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
