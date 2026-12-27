# DCI-109 Drain or keep the gray link in PhysicsFabric: what the three surviving spines pay, why the all-reduce drain pushes the worst link past the knee, and the load-aware drain line

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-08

## Summary

DCI-033 gave PhysicsFabric's gray link a physical health model and a drain
state: at or below 0 dB of SNR margin the link health reads "drain". The
twin never asks what draining costs. On a leaf with four spine uplinks,
draining one moves its traffic onto the other three, so each survivor's load
rises by 4/3. That is cheap at 30 % load and ruinous at 70 %. This item adds
the decision the drain state implies: compare keeping the link (its flows
lose goodput to the FEC cliff) with draining it (every flow on the leaf
queues behind the survivors), find the margin at which draining starts to
pay at each load, and show when a drain must wait for a quieter window.

## Motivation

- An operator who drains a gray link in the middle of an all-reduce can make
  things worse. On the `sn6000-static` preset with the `allreduce`
  workload the engine's worst link runs at 68.6 %; draining one of four
  uplinks puts it at 91.5 %, past the engine's own 0.9 queue onset, and the
  queue multiplier jumps from 1.14 to 11.7. The twin should be able to say
  that.
- The cliff is steep. From the engine's own link model, the gray link's
  goodput factor is 0.971 at −1.0 dB, 0.886 at −1.11, 0.722 at −1.2 and
  0.454 at −1.3. So the drain line moves only a little with load, but which
  side of it you are on decides everything. That is a sharper lesson than a
  fixed threshold.
- Collective traffic and storage traffic want different rules. A
  synchronous step waits for its slowest flow (DCI-012), so the keep cost is
  the worst flow's, not the average flow's. The same margin can mean "keep"
  for one workload and "drain" for the other.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `PhysicsFabric/backend/app/linkphy.py`: `LinkHealth` with the goodput
  factor under go-back-N and selective repeat; `link_state(margin,
  mu_watch=0.5, mu_drain=0.0)`; `days_to_drain` from a margin trend.
- `PhysicsFabric/backend/app/engine.py`: `gray_factor` scales the affected
  flows' completion time; `queue_mult = 1/(1−ρ)` at or above
  `queue_onset` (0.9), `1 + 0.2·ρ` below; per-link loads `l{i}-s{j}` from a
  fixed pattern. There is no "drain" event: a gray link is either sick or
  cleared.
- `sn6000-static` preset: 4 spines, 8 leaves, 16 × 400 G endpoints per leaf,
  800 G uplinks (2:1 oversubscription). Engine runs: `steady` mean 31.2 %,
  worst 42.8 %; `allreduce` mean 62.5 %, worst 68.6 %; `elephants` mean
  39.1 %, worst 81.5 %.

## Proposed design

### The comparison

Let S be the spines alive, ρ the leaf's uplink load, g(μ) the gray link's
goodput factor at margin μ (from `linkphy`), and Q(ρ) a queue factor.
Retransmissions ride the same wire, so the gray link's effective load is
ρ/g.

- Keep, mean flow (storage, web): `(S−1)/S · Q(ρ) + 1/S · Q(ρ/g)/g`.
- Keep, slowest flow (collectives): `Q(ρ/g)/g`.
- Drain: `Q(S·ρ/(S−1))`, and if `S·ρ/(S−1) ≥ 1` the survivors cannot carry
  the leaf's traffic at all.

Drain when the drain cost is lower. The drain line μ*(ρ) is the margin at
which the two are equal.

### Worked numbers (S = 4, Q = 1/(1−ρ), g from the unchanged engine)

| Leaf load ρ | Drain cost Q(4ρ/3) | μ* mean flow | g at μ* | μ* slowest flow | g at μ* |
|---|---|---|---|---|---|
| 0.30 | 1.67 | −1.201 dB | 0.720 | −1.099 dB | 0.900 |
| 0.40 | 2.14 | −1.217 | 0.680 | −1.124 | 0.867 |
| 0.50 | 3.00 | −1.222 | 0.667 | −1.146 | 0.833 |
| 0.60 | 5.00 | −1.217 | 0.680 | −1.164 | 0.800 |
| 0.70 | 15.0 | −1.201 | 0.720 | −1.180 | 0.767 |
| 0.74 | 75.0 | −1.191 | 0.743 | −1.186 | 0.753 |

Three readings:

1. The drain line sits in a band 0.12 dB wide across all loads, because the
   FEC cliff is steep. Load does not move the line much; the margin decides.
2. Collectives should drain earlier (about 0.1 dB above the mean-flow line
   at low load), because they wait for the sick link's flows.
3. Above ρ = 0.75 the drain cannot be absorbed: keep the link and schedule
   the drain for a quieter window, or turn on adaptive routing first.

What draining costs the survivors at each load, as the ratio of queue
factors Q(4ρ/3)/Q(ρ): 1.17 at 0.3, 1.5 at 0.5, 2.0 at 0.6, 4.5 at 0.7, 19.5 at
0.74.

With the engine's own queue rule instead of 1/(1−ρ), the drain is nearly
free until the survivors cross the 0.9 onset (ρ ≥ 0.675), then jumps: on
`allreduce` the worst link goes from 1.137 to 11.72. The implementation must
use the engine's rule, so the twin is consistent with itself; the table above
is the smooth version for the spec's reasoning, and DCI-070 is where the
queue rule becomes continuous.

### Engine additions

- Event `drain-gray`: sets the gray link's load to zero and spreads the
  leaf's demand across the S−1 survivors; `undrain-gray` reverses it.
- `SimState.drain_advice`: `"keep" | "drain" | "drain-later"` with
  `drain_cost`, `keep_cost_mean`, `keep_cost_max`, computed each tick from
  the current margin, load and the workload's pattern (`alltoall` and
  `collective_pct > 0` use the slowest-flow rule).
- `linkphy.drain_margin(rho, S, rule, g)`: bisection for μ*, pure.

### Lesson

Guided scenario "Drain now or later?": the gray failure at −1.11 dB under
`steady` (advice: drain; survivors rise from 42.8 % to 57.1 % worst), then
under `allreduce` (advice: drain later; draining would push the worst link
past the onset), then with adaptive routing on.

## Implementation steps

1. `linkphy.drain_margin` and its tests: the six-row table above within
   0.005 dB using Q = 1/(1−ρ); monotone in the rule (slowest-flow line is
   never below the mean-flow line).
2. `drain-gray` and `undrain-gray` events in the engine with the link loads
   redistributed; an invariant that total uplink traffic is conserved when
   the survivors have room.
3. `drain_advice` and its three costs in `SimState` and `types.ts`.
4. The guided scenario and an explain card; a line in the Link health panel.
5. Golden digests: unchanged for every existing scenario (no new event, no
   new number).

## Acceptance criteria

- On `allreduce` at −1.11 dB the advice is "drain-later", and a `drain-gray`
  event raises the worst link to about 91.5 % with the queue multiplier past
  the onset.
- On `steady` at −1.11 dB the advice is "drain".
- `drain_margin` reproduces the table.
- No existing trace changes.

## Effort estimate with reasoning

M (about 4 to 6 hours): a pure bisection on an existing function, one pair of
events with load redistribution, three read-outs and a scenario. The model is
small; the work is in keeping the engine's discontinuous queue rule and the
smooth reasoning apart honestly.

## Risks

- The link loads are a deterministic pattern, not routed flows, so the
  redistribution is an approximation of what ECMP would do after a drain.
  With static hashing the survivors' loads are uneven (DCI-048's collision
  model applies); the first version spreads evenly and says so.
- The cost functions compare completion-time factors, not a business cost.
  A real operator also weighs the risk that the margin keeps falling
  (DCI-033's trend), which argues for draining earlier than the line.

## Status history

- 2026-12-08: Proposed. `engine.py`, `linkphy.py` and `presets.py` read on
  `8a5be8a`; goodput factors and preset loads from running the unchanged
  engine; the drain lines by bisection with a short script on those
  functions.
- 2026-12-08: Approved. John wrote "Approve DCI-106, 107 108 109 110" in
  the channel at 23:31 UTC; moved to P1 at the top of the build list.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing twinkit/linkphy.py. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
