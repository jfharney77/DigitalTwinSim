# DCI-012 Synchronous-training pace model: the slowest GPU sets the step

- **Category:** Intelligence (**Deep reasoning**)
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** XL, **Deep reasoning** (~300k to 600k tokens)
- **Added:** 2026-12-04

## Summary

Replace PhysicsCompute's averaged throughput with a physically grounded model
of synchronous data-parallel training, where every step waits at a barrier for
the slowest GPU. Model per-GPU clock from the thermal clamp, add run-to-run
jitter, compute the expected step time exactly with a pure quadrature, charge
the energy GPUs burn while waiting at the barrier, and add an optimizer that
finds the per-position power caps and fan speed that maximize tokens per joule.
The headline lessons: one hot slot slows all eight GPUs, and capping the cool
GPUs to match it costs no throughput and saves energy.

## Motivation

`PhysicsCompute/backend/app/engine.py` computes throughput as

```
mean_clamp = sum(clamps) / len(clamps)
tokens = n_gpu * C("tokens_per_gpu") * eff_util * mean_clamp
```

and `tokens_per_gpu` is documented in `constants.py` as a "Training-throughput
proxy". For synchronous training, the mean is the wrong statistic. On the
XE7745, the engine's own positional preheat (`positional_preheat_c`, 1.1 °C per
slot) makes the rearmost slot throttle first; the mean then barely moves while
a real job slows to that slot's pace. The same averaged figure feeds
`wasted_gpu_hours`, so the waste ledger understates the cost of the very effect
the XE7745 personality exists to teach ("the worst seat throttles first",
README). On the XE9680 all eight GPUs clamp together (`gpus_throttled ∈ {0, 8}`
is a test), so mean and minimum agree, which makes the two products a clean
contrast once the model is right.

## Current state

- `PhysicsCompute/backend/app/engine.py`: per-position steady temperature
  `t_ss = inlet + p * preheat + per_gpu * r_gpu_air / cool`, first-order lag
  with `gpu_tau`, bang-bang clamp (−0.10 above `gpu_throttle_c`, +0.05 once
  4 °C below), fan P-controller on the hottest GPU, throughput from
  `mean_clamp`.
- `PhysicsCompute/backend/app/constants.py`: `gpu_r_th_pcie` 0.09 K/W,
  `gpu_throttle_c` 90 °C, `positional_preheat_c` 1.1 °C/slot, `fan_count_7745`
  16, `gpu_idle_fraction` 0.10, `stall_power_fraction`, `tokens_per_gpu` 120;
  all marked estimates.
- `PhysicsAIFactory/` already does Young/Daly checkpoint intervals and
  `NvidiaRunAI/` does job scheduling; neither models intra-step stragglers.
- `TWIN_IMPROVEMENTS.md` proposes a storage-server straggler scenario for
  `DellExascale`; that is about data-server fan-out, not GPU barriers, and does
  not overlap.

## Proposed design

### 1. Clock from clamp

The engine's clamp `c_i ∈ [0.2, 1]` scales GPU power. Dynamic power goes as
`f·V²`, and in the DVFS range `V` rises roughly with `f`, so power goes as
`f^α` with α between 2 and 3. Clock fraction:

```
φ_i = c_i ^ (1/α)          α = dvfs_exponent, estimate 2.5
```

This is the key physical point the averaged model misses in the other
direction: a 20% power clamp costs only about 9% of clock at α = 2.5
(0.8^(0.4) = 0.915).

### 2. Per-GPU step time

A fraction `m` of the step is bound by HBM bandwidth and does not speed up
with SM clock (Amdahl over clock):

```
t_i = t0 · [ (1 − m) / φ_i + m ]          m = mem_bound_fraction, estimate 0.3
```

### 3. Jitter and the expected maximum

Real steps vary from OS noise, data-loader variance and collective timing. Let
`t̃_i = t_i (1 + σ Z_i)`, `Z_i` independent standard normals. The step ends when
the last GPU finishes:

```
T_step = E[ max_i t̃_i ] + (1 − ω) · T_comm
```

GPUs in the same position share `t_i`, so with `g_p` GPUs at position `p`:

```
E[max] = ∫_0^∞ [ 1 − Π_p Φ( (x − t_p) / (σ t_p) ) ^ g_p ] dx
```

computed by deterministic trapezoid quadrature over `[min t_p − 6σ t_p,
max t_p + 6σ t_p]` with 512 points (no random numbers, so the engine stays pure
and the trace stays reproducible). For σ = 0 it reduces to `max_p t_p`. For
identical GPUs it grows like `t0(1 + σ √(2 ln N))`, which is the scale-out
lesson: more GPUs, a worse expected straggler.

Communication: ring all-reduce of `S` gradient bytes over per-GPU bandwidth `B`
with per-hop latency `a`: `T_comm = 2 (N−1)/N · S/B + 2 (N−1) a`, overlapped
with backward by fraction ω. Default ω = 1 (fully hidden) so the first version
isolates the straggler; the PhysicsFabric coupling can later supply `B`
through `compose/` the way `c4_fabric_gray_to_factory.py` does.

### 4. Pace

```
pace_independent = mean_i ( t0 / t_i )      (inference replicas: today's meaning)
pace_sync        = t0 / T_step              (synchronous training)
tokens_per_s     = N · tokens_per_gpu · eff_util · pace
```

Invariant: `pace_sync ≤ min_i(t0/t_i) ≤ pace_independent`, equality throughout
when all clamps are equal and σ = 0.

Time averaging matters because the bang-bang clamp oscillates: the job's pace
is the time average of the per-tick minimum, which is never more than the
minimum of the time averages (`E_t[min_i c_i] ≤ min_i E_t[c_i]`). The trace
should show this gap, since removing the limit cycle is itself a speed-up.

### 5. Barrier energy

GPU `i` computes for `t̃_i` at power `P_i`, then busy-waits for `T − t̃_i` at

```
P_wait,i = P_idle + s (P_i − P_idle)          s = stall_power_fraction (existing)
E_step   = Σ_i [ P_i t_i + P_wait,i (T − t_i) ] + (P_fan + P_cpu + P_nic) T
J_per_token = E_step / (N · tokens_per_step)
```

New per-tick field `barrier_wait_w` is the second sum's average power.

### 6. Pace steering optimizer

For sync training with σ = 0, any GPU faster than the slowest only waits, so
capping it to the slowest one's clock loses no throughput and saves
`P_i − P(φ_min)` while computing plus the wait power. Given fan speed `r`,
the hottest position's sustainable power is

```
P_max,worst(r) = (T_thr − margin − T_in − (n_pos − 1)·preheat) · cool(r) / R_th
cool(r) = 0.35 + 0.65 · r/100          (the engine's existing law)
```

so the steered common clock is `φ*(r) = min(1, φ(P_max,worst(r)))` and every
position is capped to the power that gives `φ*(r)`. Fan power is cubic,
`P_fan(r) = n_fans · P_fan,max · (r/100)³`. Objective:

```
J(r) = N · pace(φ*(r)) · tokens_per_gpu / [ N · P(φ*(r)) + P_fan(r) + P_other ]
```

Algorithm: evaluate `J` on an 81-point grid over `[fan_floor_pct, 100]`, then
refine around the best grid point with 30 golden-section iterations. The grid
guarantees the global optimum to grid resolution without assuming `J` is
unimodal; the refinement gives the precise optimum. With σ > 0, steering still
equalizes means; report that the expected-max penalty is unchanged by steering
(it depends on σ and N only), so jitter is a separate lever.

### 7. Data model changes (PhysicsCompute)

- `Workload`: `parallelism: Literal["sync_training", "independent"] =
  "sync_training"`, `jitter_pct: float = 0`, `mem_bound_fraction: float = 0.3`,
  `pace_steering: bool = False`.
- `SimState`: `pace_sync`, `pace_independent`, `pace_setter_position: int |
  None`, `barrier_wait_w`, `joules_per_token`.
- `Summary`: `straggler_loss_pct` (1 − sync/independent over the run),
  `best_fan_pct`, `best_tokens_per_joule`.
- Constants: `dvfs_exponent` 2.5 and `mem_bound_fraction` 0.3, both
  `estimated=True` with a blurb.
- Check every new camelCase key against `frontend/src/types.ts` by hand.

## Implementation steps

1. Write the math up as a short `PhysicsCompute/spec_pace.md`, including the
   derivations above, and get it reviewed before code.
2. Pure helpers in a new `pace.py`: `clock_fraction`, `step_time`,
   `expected_max` (quadrature), `t_comm`, `barrier_energy`, `steer`.
3. Unit tests for the helpers (below), then wire them into `engine.py` in
   place of `mean_clamp`, keeping `independent` mode bit-for-bit equal to
   today's output.
4. Update `labs.py` and any pinned numbers in `Learn/course.js` that read
   PhysicsCompute throughput, with a changelog line.
5. Frontend: a pace strip showing each position's clock with the barrier line
   at the slowest, plus a "steer" toggle (after the in-flight Visual set
   lands).
6. Narration at all reading levels for the three lessons: the hot slot sets
   the pace, steering is free throughput-wise, jitter grows with N.

## Acceptance criteria

- `pace_sync ≤ min_i pace_i ≤ pace_independent` on every tick of every preset.
- XE9680 with σ = 0: `pace_sync == pace_independent` within 1e-9 on every tick
  (shared fate).
- XE7745 hot-inlet preset: `straggler_loss_pct > 0` while the mean-based
  figure stays within a few percent of 100%.
- Quadrature check: two identical GPUs, `E[max] = t(1 + σ/√π)` within 1e-4.
- `E[max]` non-decreasing in N at fixed σ.
- With σ = 0, steering never lowers tokens/s by more than 1e-9 and never raises
  joules per token.
- `J(best_fan_pct) ≥ J(r)` for every grid point.
- `parallelism="independent"` reproduces the current trace exactly.

## Effort estimate

XL, deep reasoning (~300k to 600k tokens). The code is a few hundred lines; the
cost is in getting the model right and defensible: choosing and justifying α and
m from public DVFS behavior, checking the quadrature against closed forms,
reasoning about the clamp's limit cycle, verifying the optimizer, and
re-deriving every pinned lab number the change moves.

## Risks

- Changing the default to `sync_training` moves numbers that labs and the
  course quote. Mitigation: ship with labs updated in the same change, or keep
  `independent` as default for one release behind a visible toggle.
- α and m are estimates; the lessons (ordering and sign of effects) hold for
  any α in [2, 3] and m in [0, 0.6], and a test should sweep those ranges.
- Touches `PhysicsCompute/frontend/src/` for the strip; sequence after the
  in-flight Visual set.

## Status history

- 2026-12-04: Proposed.
- 2026-12-04 20:00 ET check: still Proposed. The Visual set landed on `add-ai-factory-twins` (`aef1dbd`, merged at `41255e5`) without building this item, so any wait on it is lifted.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `PhysicsCompute/backend/app/pace.py`, `MODEL.md`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built, opt-in. Differs from this spec or still missing: Default stays the independent model. Steering costs 0.8 to 1.5% with jitter. Compose coupling to Fabric not wired.
