# DCI-084 PhysicsAIFactory's power cap through the clock: a warm spell costs 1.8 % of tokens, not 6.3 %

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-06

## Summary

When the facility hits its megawatt budget, PhysicsAIFactory sheds load by
lowering GPU *utilization*: tokens fall one for one with the dynamic power
removed. Real accelerators are capped by lowering their clock and voltage,
and dynamic power falls much faster than the clock (`C·V²·f`). The suite
already knows this: PhysicsCompute uses `dvfs_exponent = 2.5` and a
memory-bound share of the step that does not stretch when the clock slows
(DCI-012's pace model). The factory capstone does not.

This item makes the factory's cap act through the clock, with the same
exponent and step-time model as PhysicsCompute, and falls back to
utilization shedding only below a clock floor. On the `warm-day` guided
scenario the capped hours lose **1.8 %** of tokens per second instead of
**6.3 %**, and the warm spell costs **0.72 billion** tokens instead of
**2.48 billion**.

## Motivation

- `PhysicsAIFactory/backend/app/engine.py` lines 230 to 262: when
  `facility_mw > mw_budget`, the engine solves `u_max` so that IT × PUE
  equals the budget and sets `u = min(u0, u_max)`; `tokens_per_s = online ×
  tokens_per_gpu_s × u`. The module docstring calls this "load shedding as
  arithmetic", and the `warm-day` narration says the cap "comes straight
  out of GPU clocks", but the arithmetic is linear in watts, which a clock
  cap is not.
- Two twins in one suite disagree about the same physics. DCI-015's fact
  check compares numbers, not models, so it cannot catch this; the
  inconsistency shows only when a reader compares the lessons.
- The lesson matters for a facility planner: a power cap is a much cheaper
  instrument than the linear model says, which changes how much headroom a
  site should buy.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- Engine, as above. Per-GPU power is `idle_w + (peak_w − idle_w) × pu` with
  `idle_w = gpu_idle_fraction × peak_w` (0.12, estimate) and
  `pu = min(1, u × power_k)`, where `power_k ≥ 1` charges busy-waiting
  during data starvation (`stall_power_fraction`).
- `PhysicsCompute/backend/app/pace.py`: `clock_fraction(clamp, alpha) =
  clamp ** (1/alpha)` and `step_time(phi, mem_bound) = (1 − mem_bound)/phi
  + mem_bound`. `PhysicsCompute/backend/app/constants.py` holds
  `dvfs_exponent` 2.5 (estimate, with its C·V²·f reasoning) and
  `PhysicsCompute/backend/app/models.py` defaults `mem_bound_fraction` to
  0.3.
- `PhysicsAIFactory/backend/app/presets.py` `warm-day` scenario: the
  `FACTORY` build (8 racks × 72 GPUs at 1,200 W), budget 0.95 MW, PUE rises
  by 0.2 from t = 250 h to t = 350 h.

### What the engine does today on `warm-day`

Run on that branch while writing the spec:

| | t = 240 h | t = 260 h (capped) |
|---|---|---|
| PUE | 1.15 | 1.35 |
| Facility MW | 0.8536 | 0.95 (at budget) |
| GPU MW | 0.6661 | 0.6294 |
| GPU utilization | 95.9 % | 89.8 % |
| Tokens/s | 110,444.7 | 103,494.3 |

`power_capped_hours` = 99 over the run; the summary reports 140.361 billion
tokens.

## Proposed design

### The cap as a clock

Per GPU, with `u` the work fraction the factory offers (data, fabric,
checkpoint tax, ramp, as today) and `φ ∈ [φ_min, 1]` the clock fraction:

```
P_gpu(u, φ) = idle_w + (peak_w − idle_w) · pu · φ^α         α = dvfs_exponent
speed(φ)    = 1 / ((1 − m) / φ + m)                          m = mem_bound_fraction
tokens/s    = online · tokens_per_gpu_s · u · speed(φ)
```

When the budget binds, solve for the clock first, holding `u = u0`:

```
φ* = ((P_allowed − idle_w) / ((peak_w − idle_w) · pu0))^(1/α)
```

If `φ* ≥ φ_min`, run at `φ*`. Otherwise run at `φ_min` and shed the rest
by utilization exactly as today. `P_allowed` comes from the same budget
solve the engine already does (`gpu_allowed / online`), so the facility
balance identities in the docstring still hold every tick.

### Worked check on `warm-day`

Allowed per-GPU power at t = 260 h is 629,400 W / 576 = 1,092.7 W; idle
144 W; dynamic range 1,056 W; `u0 = 0.959`, `pu0 = u0` (data keeps up).

- Today: `u = (1092.7 − 144) / 1056 = 0.8984`, tokens × 0.9368 (−6.3 %).
- Clock cap: `φ^2.5 = 948.7 / (1056 × 0.959) = 0.9368`, `φ = 0.9742`,
  `speed = 1 / (0.7/0.9742 + 0.3) = 0.9818`, tokens × 0.9818 (−1.8 %).
- The loss depends on the memory-bound share: 2.58 % at `m = 0`, 1.82 % at
  `m = 0.3`, 1.05 % at `m = 0.6`.
- Over the 99 capped hours: 110,444.7 × (1 − 0.9368) × 3,600 × 99 ≈ 2.48 ×
  10⁹ tokens lost today, against 110,444.7 × (1 − 0.9818) × 3,600 × 99 ≈
  0.72 × 10⁹ with the clock cap.

How the gap grows with the depth of the cap (fraction of dynamic power
allowed, `m = 0.3`):

| Dynamic power allowed | Clock φ | Tokens, linear shedding | Tokens, clock cap |
|---|---|---|---|
| 90 % | 0.959 | 0.900 | 0.971 |
| 80 % | 0.915 | 0.800 | 0.939 |
| 70 % | 0.867 | 0.700 | 0.903 |
| 60 % | 0.815 | 0.600 | 0.863 |
| 50 % | 0.758 | 0.500 | 0.817 |

(Computed with a short script while writing; re-computed in the tests.)

### Constants and sharing

- `dvfs_exponent` and the step-time function move to `twinkit/dvfs.py`
  (with `clock_fraction` and `step_time`), and both PhysicsCompute and
  PhysicsAIFactory import them; PhysicsCompute's behaviour is unchanged.
- PhysicsAIFactory gains `clock_floor_fraction` (estimate, 0.5, labelled)
  and `mem_bound_fraction` on the job (default 0.3, the same default as
  PhysicsCompute, registered in DCI-015's fact registry so the two twins
  cannot drift).
- `cap_mode: "clock" | "utilization"` on the facility block, defaulting to
  `"clock"`; `"utilization"` reproduces today's trace for comparison and
  for the golden digest of the old behaviour.

### What the reader sees

- `SimState` gains `clock_fraction` (1.0 when not capped). The headline
  and DCI-031's power coupling gauge show "clock 97 %" when capped.
- The `warm-day` narration's numbers are re-pinned from the engine, and its
  question gains a second part: compare `cap_mode` clock against
  utilization and say why the clock costs less.
- An explain entry, "Why a clock cap is cheap", with the two formulas and
  the depth table.

## Implementation steps

1. Move `clock_fraction` and `step_time` into `twinkit/dvfs.py` with their
   tests; PhysicsCompute imports them; its golden digests do not move.
2. Add `cap_mode`, `clock_floor_fraction`, `mem_bound_fraction` and
   `clock_fraction` (models, constants with source lines, wire types).
3. Engine: solve `φ*`, apply the floor, fall back to utilization shedding;
   keep the power-balance identities. Tests: the `warm-day` worked check
   (φ 0.9742, tokens/s 108,432 ± 10 at t = 260 h), the depth table, the floor
   case (a budget deep enough that `φ*` < 0.5 sheds utilization and reports
   φ = 0.5), and `cap_mode = "utilization"` reproducing today's numbers.
4. Regenerate the golden digest for the default (clock) mode on purpose,
   with the old digest kept under `cap_mode = "utilization"`, and say so
   in the commit.
5. Narration, explain entry, headline and gauge text; README paragraph.

## Acceptance criteria

- At t = 260 h on `warm-day` with defaults, `clock_fraction` is 0.974 and
  tokens/s is within 10 of 108,432; with `cap_mode = "utilization"` every
  number in the "today" table is unchanged.
- The facility never exceeds `mw_budget` in either mode (existing property
  test passes).
- PhysicsCompute's trace is byte-identical after the move to `twinkit`.
- The two twins read `dvfs_exponent` and `mem_bound_fraction` defaults from
  one place, checked by DCI-015's registry.

## Effort estimate with reasoning

M, about 5 hours: the move to `twinkit` with tests (1 h), the engine change
and its four tests (2 h), digests, narration and explain text (1.5 h),
UI text (0.5 h). The physics is already written and tested in
PhysicsCompute; the work is wiring and keeping both twins honest.

## Risks

- HBM and fabric power do not scale with the core clock; treating the whole
  dynamic range as `φ^α` overstates the saving slightly. The spec keeps the
  same simplification PhysicsCompute makes and says so in the explain entry;
  splitting the dynamic range into core and memory parts is a follow-up.
- Real power capping on accelerators is firmware-driven and not exactly a
  single clock; the twin teaches the shape, labelled as an estimate.
- Changing the default mode moves the factory's headline token totals; the
  narration and any Learn module quoting them must be re-pinned in the same
  commit (the narration tests will fail loudly if not).

## Status history

- 2026-12-06: Proposed. `PhysicsAIFactory/backend/app/engine.py`,
  `constants.py` and `presets.py`, and `PhysicsCompute/backend/app/pace.py`,
  `constants.py` and `models.py` read on `add-ai-factory-twins` at
  `8a5be8a`; the "today" table comes from running the `warm-day` scenario
  on that branch, and the clock-cap figures from a short script using the
  same constants.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing app/dvfs.py. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
