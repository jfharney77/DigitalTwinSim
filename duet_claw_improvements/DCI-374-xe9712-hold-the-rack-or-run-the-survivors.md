# DCI-374 Hold the rack or run the survivors in DellPowerEdgeXE9712: while tray 3 waits about 92 minutes for its branch repair, holding all 72 GPUs idles 110.6 GPU-hours, and running a 64-GPU job on the other 17 trays wins whenever moving the job back to 72 costs less than about 82 minutes (89 % of the wait), saving about 80 GPU-hours at a 15-minute restart (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-16

## Summary

The XE9712 twin's coolant-fault scenario holds every GPU off while one
tray's branch is repaired, and its README is honest that this is a site
policy: "real hardware can boot 17 trays into a smaller partition". The
twin never says what the policy costs or when the other choice wins.
This item adds a small decision ledger to the scenario: GPU-hours lost by
holding against GPU-hours lost by running on the survivors and moving
back, with the break-even restart time.

## The arithmetic

Let *T* be the repair wait, *G* = 72 GPUs, *g* the GPUs the survivors'
job uses, and *R* the time to move the job back onto all 72 (checkpoint,
re-fuse the NVLink domain, restart). Work lost since the last checkpoint
is the same under both choices, so it cancels.

- **Hold:** lost = *G · T*.
- **Run the survivors:** lost = *(G − g) · T + G · R* (the unused GPUs
  while waiting, then the whole rack while the job moves back).
- **Running wins when** *R < (g / G) · T*.

With the twin's figures: *T* = `_REPAIR_DELAY_S` = 5,530 s = 1.536 h.
17 trays give 68 GPUs, and a job sized in powers of two for tensor and
pipeline parallelism uses *g* = 64 (illustrative; a job that can use 68
moves the line further in its favour).

| Restart *R* | Hold loses | Survivors lose | Saving |
|---|---|---|---|
| 5 min | 110.6 GPU-h | 18.3 GPU-h | 92.3 GPU-h |
| 15 min | 110.6 GPU-h | 30.3 GPU-h | 80.3 GPU-h |
| 45 min | 110.6 GPU-h | 66.3 GPU-h | 44.3 GPU-h |
| 82 min | 110.6 GPU-h | 110.6 GPU-h | 0 (break-even, 0.889 × T) |

So for the twin's 92-minute repair, running the survivors wins unless the
move back takes longer than about 82 minutes. Two cases flip it:

- **A job that needs the whole domain.** A model sharded across all 72
  GPUs (the "one giant GPU" the twin is about) cannot run on 68 at all;
  *g* = 0 and holding is right. The twin should say which kind of job
  the site runs.
- **A short wait.** As *T* shrinks the break-even *R* shrinks with it; a
  15-minute restart only pays for waits over about 17 minutes.

The same ledger applies to the twin's second fault (a leak under load,
"the rack waits for service"), where *T* is the service wait and is
likely much longer than 92 minutes, so the survivors' case is stronger.

## Motivation

- The twin states the hold is a policy, which invites the question of
  what it costs. A number makes the policy a choice.
- It links the twin's two lessons: liquid before silicon (the gate) and
  one domain (the fuse); the decision is exactly where they meet.
- `TWIN_IMPROVEMENTS.md` lists a "domain-partition scenario" (fusing
  2 × 36 instead of 1 × 72). This item is different: it changes no fuse
  and adds no trace, only the cost of the choice during a repair.

## Current state

Read on `add-ai-factory-twins` (`5f368ec`):

- `DellPowerEdgeXE9712/backend/app/engine.py`: coolant-fault scenario
  (`flowfault → isolate → repair → reverify`), `_REPAIR_DELAY_S = 5530`,
  `gpusInDomain` only 0 or 72, `gpusPowered <= 4 × branchesVerified`.
- `README.md`: "The modelled site runs the rack as one 72-GPU machine, so
  it holds every GPU off and does not bring up 68 ... real hardware can
  boot 17 trays into a smaller partition"; re-forming a partition is
  "not modelled".
- DCI-146 (Approved) draws the gate on `RackView`; DCI-263 sizes spare
  trays; neither prices the hold.

## Proposed design

1. `backend/app/hold.py` (pure): `hold_cost(G, T)`, `survivor_cost(G, g,
   T, R)`, `breakeven_restart(g, G, T)`, all returning hours and
   GPU-hours, with `g`, `R` and the job kind as inputs and `T` from the
   scenario.
2. `GET /api/hold?restartMin=&jobGpus=&wholeDomain=` returns the ledger
   for the coolant-fault scenario.
3. A small panel on the scenario's `repair` steps: two bars (hold,
   survivors) in GPU-hours, the break-even line, and a switch for "job
   needs all 72" that zeroes the survivors' option with a sentence why.
4. The trace and its pinned hash are unchanged.

## Implementation steps

1. `hold.py` with tests pinning 110.6, 30.3 and 80.3 GPU-hours at 15
   minutes, break-even 81.9 minutes, and zero benefit for a whole-domain
   job.
2. Endpoint and panel; copy that says the restart time and *g* are
   illustrative and that partitioning is a real fabric-manager capability
   the twin does not simulate.
3. README paragraph under the coolant-fault scenario.

## Acceptance criteria

- The table reproduces from the scenario's own `_REPAIR_DELAY_S`.
- Break-even equals (g / G) × T for any inputs (property test).
- The whole-domain switch removes the survivors' option.
- The scenario trace hash is unchanged.

## Effort estimate

M (2 to 4 hours): closed-form arithmetic, one endpoint, one panel.

## Risks

- The restart time depends on checkpoint size and storage, which the twin
  does not model; show it as a slider with a labelled default.
- Moving a job back is not free of risk (a second fault during the move);
  the ledger counts only time.

## Status history

- 2026-12-16: Proposed (catalog run, 16:00 ET slot, started from the
  channel). Repair time read from `engine.py` on `5f368ec`; GPU-hours
  computed here.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
