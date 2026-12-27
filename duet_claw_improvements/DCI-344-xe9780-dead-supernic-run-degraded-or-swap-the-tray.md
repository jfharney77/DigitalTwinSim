# DCI-344 One dead SuperNIC on DellPowerEdgeXE9780: run degraded or swap the GPU tray now. With the NICs on the baseboard a repair takes all eight GPUs out, while running on seven ports sends two GPUs' scale-out traffic through one port; with communication a quarter of a training step and no overlap the job runs 20 % slower, so a restart on a spare node pays off after about 2.5 hours and a tray swap with no spare after about 22.5 hours, while a job that hides communication under arithmetic loses nothing until communication passes a third of the step (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-15

## Summary

The XE9780 twin's lesson is that the network moved onto the GPU board:
eight ConnectX-8 SuperNICs on the HGX B300 baseboard, one per GPU,
`pcieSlotsUsedForGpuNetworking == 0`. Its README names the cost in one
line: "a NIC fault is a GPU-tray service event". The twin never plays that
cost out.

Add a decision read-out for one failed SuperNIC: **keep the job running
on seven ports until the next maintenance window, move it to a spare node
now, or stop for a tray swap now?** The answer depends on three numbers a
reader can set: how much of a training step is scale-out communication,
whether the framework overlaps it with arithmetic, and how long each
repair path takes.

## Model

A synchronous data-parallel step on each node takes compute `c` and
scale-out communication `m` per GPU, with `φ = m / (c + m)` the
communication share. Each GPU's traffic leaves through its own port
(rail-optimized fabric). With one port dead, that GPU's traffic must go
over NVLink to a neighbour and out of the neighbour's port (the
assumption to confirm in step 1; NCCL calls this PXN), so one port carries
twice its share and the slowest port sets the step.

```
no overlap:   step = c + 2m            slowdown s = (c + 2m)/(c + m) = 1 + φ
full overlap: step = max(c, 2m)        no loss while 2m ≤ c, i.e. φ ≤ 1/3
loss rate:    ℓ = 1 − 1/s              (job-hours lost per hour)
```

Choices, with `W` the hours until the next window:

| Choice | Cost in job-hours |
|---|---|
| Run degraded until the window | `W · ℓ` (then a tray swap inside the window, outside the job's time) |
| Restart on a spare node now | `r` (checkpoint reload plus half a checkpoint interval of lost work) |
| Stop now for a tray swap, no spare | `R + r` (the tray out and back, burn-in, then the restart) |

Break-even window: degrade if `W < (r + R) / ℓ` (with `R = 0` when a
spare exists).

Numbers with `r = 0.5 h` and `R = 4 h` (both estimates, set by the
reader):

| `φ` | Loss, no overlap | Break-even with a spare | Break-even, tray swap |
|---|---|---|---|
| 0.10 | 9.1 % | 5.5 h | 49.5 h |
| 0.20 | 16.7 % | 3.0 h | 27.0 h |
| 0.25 | 20.0 % | 2.5 h | 22.5 h |
| 0.30 | 23.1 % | 2.2 h | 19.5 h |

With full overlap all four rows lose nothing, so running degraded until
the window is free until `φ` passes 1/3. The lesson: on this server the
cost of a NIC fault depends less on the NIC than on the job's
communication share and on whether there is a spare node, because the
repair always takes eight GPUs.

For contrast, the XE9680 twin's NICs sit in PCIe slots; a slot NIC swap
most likely still needs the server powered down (to confirm in Dell's
XE9680 service manual), so `R` would be shorter (no tray) but not zero. The read-out can show both `R` values side by side if the
XE9680's service figures are found.

## Motivation

Operators of GPU servers ask exactly this when one port goes dark, and the
twin already has the anatomy to draw it: each GPU's fabric path is
computed (`fabric_path`), so the twin can show which GPU loses its port
and which neighbour's port carries double. The model is small and every
input is a reader setting, so nothing pretends to be a measured fact.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellPowerEdgeXE9780/backend/app/engine.py`: `GPUS`, `_ids`,
  `fabric_path(anatomy, gpu_id)`, `slots_on_gpu_fabric_paths(anatomy)`,
  `simulate()` (the power-on trace).
- `DellPowerEdgeXE9780/backend/app/anatomy.py`: GPU, SuperNIC and OSFP
  cage regions with `fabric` links.
- `DellPowerEdgeXE9780/frontend/src/components/NodeView.tsx`,
  `PowerOnCounters.tsx`, `PowerOnControls.tsx`.
- `README.md`: "a NIC fault is a GPU-tray service event".
- DCI-156 draws each GPU's lane on `NodeView`; it does not model a
  failure. No other item or repo spec covers a NIC fault here.

## Proposed design

- `DellPowerEdgeXE9780/backend/app/nicfault.py` (pure):
  `degraded_slowdown(phi, overlap) -> float`,
  `choices(phi, overlap, window_h, restart_h, tray_h, spare) -> list[Choice]`
  with each choice's job-hour cost and the break-even window, and
  `rerouted_paths(anatomy, dead_gpu)` that reuses `fabric_path` to name the
  neighbour whose port carries two GPUs (the neighbour chosen as the
  NVLink-adjacent GPU in the anatomy's order; the rule is data).
- `GET /api/nic-fault?phi=&overlap=&window=&restart=&tray=&spare=`
  returning the choices and the rerouted paths.
- Frontend: a small panel beside `PowerOnCounters` with the four inputs
  and a three-row result; `NodeView` greys the dead port and draws the
  doubled path on the neighbour (reusing DCI-156's lane drawing when it
  lands, else a plain stroke).

## Implementation steps

1. Confirm from NVIDIA's NCCL documentation how traffic is routed when a
   GPU's own NIC is down (PXN or the job failing outright), and from
   Dell's XE9780 service manual what a SuperNIC replacement involves and
   whether the tray is a field-replaceable unit. If the job simply fails,
   the "run degraded" row becomes "not possible" and the item says so.
2. Write `nicfault.py` with tests: `degraded_slowdown(0.25, False) ==
   1.25`; `degraded_slowdown(0.3, True) == 1.0`;
   `degraded_slowdown(0.4, True) == 0.8/0.6`; break-even 2.5 h and 22.5 h
   for the table's φ = 0.25 row; the rerouted path for each of the eight
   GPUs ends at a different GPU's port.
3. Add the endpoint and the panel; mark every input as a reader setting.
4. Backend tests, `npm run build`, `tools/check_twins.py`.

## Acceptance criteria

- The panel reproduces the table above for its default inputs.
- With overlap on and φ below 1/3 the panel says running degraded costs
  nothing until the window.
- `NodeView` shows the dead port and the doubled neighbour path.
- The power-on trace and its invariants are unchanged.

## Effort estimate

M (about 5 hours): a pure module of three functions with tests, one
endpoint, one panel and a small `NodeView` overlay. Step 1's reading is
the main uncertainty.

## Risks

- If the framework does not reroute through a neighbour, the model is
  wrong in kind, not degree; step 1 decides before any code is written.
- Real communication is not a single number; the panel says φ is the
  scale-out share of a step and links to the GPU twin's pace model
  (DCI-012) for where it comes from.
- Spare-node and repair times vary by site; they are inputs, never
  defaults presented as Dell's.

## Status history

- 2026-12-15: Proposed (catalog run, 16:00 ET slot). Table computed in a
  scratch script from the formulas above; every input is an estimate.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
