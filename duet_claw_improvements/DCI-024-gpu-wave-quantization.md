# DCI-024 Wave quantization in the GPU twin: when the tiles do not fill the SMs

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-04

## Summary

The GPU twin's cost model assumes every lane on the die is busy for the whole
compute phase: `compute_cycles_total = MACs / effective_macs_per_cycle`. But
the twin's own mapping puts each output tile on one SM. When the number of
tiles is not a multiple of the number of SMs, the last wave runs with SMs
idle, and when there are fewer tiles than SMs, some SMs never work. Add the
wave model to `analyze()`: per-SM work, the makespan, wave efficiency, and the
stream-K alternative that splits the K loop across SMs to fill the last wave,
at the cost of a fix-up for tiles split between SMs. Show it as a per-SM bar
strip under the counters.

## Motivation

- It is the next lesson after tiling and occupancy: picking T changes not only
  intensity (spec_04) and occupancy (spec_24) but how evenly the work lands on
  SMs. A larger tile can be slower purely because it leaves SMs idle.
- It corrects a real gap between the trace and the numbers. `mapping.py`
  says "a whole output tile is assigned to one SM", yet `analyze()` divides
  total MACs by the whole die's rate, as if tiles could spread across SMs.
- Real profiles make the effect large. On `H100-SXM` (132 SMs in the twin's
  profile), N = 64 with T = 8 gives 64 tiles: one wave, 68 SMs idle, wave
  efficiency 48 %. On `Generic-128` (8 SMs), N = 12 with T = 4 gives 9 tiles:
  the ninth runs alone in a second wave, efficiency 56 %.
- spec_10's per-SM Gantt shows the straggler tail, but only for live CUDA
  runs on the probe; the simulated twin has no per-SM picture at all.

## Current state

- `GPU/backend/app/engine.py` (`add-ai-factory-twins`): `analyze()` computes
  `load_cycles_total`, `compute_cycles_total = ceil(mac_total / eff_macs)`,
  `serial_cycles`, `pipelined_cycles` (spec_05), occupancy (spec_24) and the
  NVLink two-die estimate (spec_27). Nothing counts tiles per SM.
- `GPU/backend/app/mapping.py`: `tile_aware_core()` assigns tile
  `tile_row · num_tile_cols + tile_col` to SM `tile_index % num_sms`.
- `GPU/backend/app/profiles.py`: SM grids of 8 (`Generic-128`), 16
  (`Generic-512`), 24 (`RTX-4060-Laptop`), 132 (`H100-SXM`), 160
  (`B300-Blackwell-Ultra`), 170 (`RTX-5090`) and 304 CUs (`MI300X`). `N` is
  at most 64 (`Workload.n`).
- `GPU/spec_10_per_sm_gantt.md` (live probe spans) and `spec_24` (occupancy)
  are related but do not model waves. Searched both branches for "wave
  quantization", "tail effect", "stream-K" and "split-K": none. Distinct from
  DCI-005 (tile autotuner), which can use this model as one more objective, and
  DCI-016 (roofline chart).

## Proposed design

### 1. Data-parallel (today's mapping) makespan

Let `S` be the SM count, `r_sm = eff_macs / S` the per-SM MAC rate, and let
the output be cut into tiles `τ` with sizes `m_τ × n_τ` (edge tiles are
smaller) over the full `K`. With the existing round-robin, SM `s` gets tiles
`{τ : index(τ) mod S = s}`:

```
work_s   = Σ_{τ on s} m_τ · n_τ · K            (MACs)
makespan_dp = ceil( max_s work_s / r_sm )
ideal       = ceil( mac_total / eff_macs )       (today's compute_cycles_total)
wave_efficiency = ideal / makespan_dp            (in (0, 1])
waves = ceil( tiles / S )
```

For equal tiles this reduces to `tiles / (S · waves)`. Occupancy does not help:
two resident blocks on one SM share its lanes, so `r_sm` is unchanged; the
spec says this in the copy so occupancy and waves are not confused.

### 2. Stream-K alternative

Cut the work into units of one K-step of one tile (`m_τ × n_τ × T` MACs;
`U = Σ_τ ceil(K/T)` units). Give each SM a contiguous run of
`ceil(U / S)` units in tile-major order. A tile whose units span two or more
SMs is split: each non-final SM writes a partial `m_τ × n_τ` accumulator to
global memory and the finishing SM reads and adds it.

```
makespan_sk = ceil( max_s work_s^{sk} / r_sm ) + fixup_cycles
fixup_cycles = max over split tiles of
               ceil( partials · m_τ · n_τ · acc_bytes · 2 / bytes_per_cycle )
splits ≤ S − 1
```

`acc_bytes` is 4 (fp32 accumulators) in every dtype mode. The fix-up is on the
critical path only for the SM that finishes the tile, hence the max. Choose
per launch: `best = min(makespan_dp, makespan_sk)`, and report which won and
why.

### 3. Worked example (Generic-128, cuda mode)

`S = 8`, N = 12, T = 4: 9 tiles of 4 × 4 over K = 12, so 3 units each,
`U = 27`. If `r_sm = 16` MACs per cycle, a unit is 64 MACs = 4 cycles.

- Data-parallel: SM 0 has 2 tiles = 6 units = 24 cycles; ideal is
  27 × 4 / 8 = 13.5 cycles; wave efficiency 56 %.
- Stream-K: each SM gets at most 4 units = 16 cycles; 27 = 8 × 3 + 3 means a
  handful of tiles split; with one partial each, fix-up is
  `ceil(16 · 4 · 2 / bytes_per_cycle)` cycles. Stream-K wins unless memory is
  very slow.

The implementation must recompute these from the real profile constants
(bytes per cycle, lanes per SM) rather than trust this example.

### 4. Data model

`Summary` gains: `tiles`, `waves`, `sm_work_macs: list[int]` (length S,
capped at 512 entries), `makespan_dp_cycles`, `makespan_sk_cycles`,
`split_tiles`, `fixup_cycles`, `wave_efficiency`, `schedule`
(`"data_parallel" | "stream_k"`). Mirror in `types.ts` and check the camelCase
of `sm_work_macs` and `makespan_sk_cycles` by hand (CLAUDE.md's alias gotcha).

`serial_cycles` and `pipelined_cycles` are left as they are for one release,
with new `serial_cycles_waves` and `pipelined_cycles_waves` beside them that
use the makespan in place of `compute_cycles_total`, so existing tests and the
diff view (spec_11) keep their meaning. A later change can switch the
headline.

### 5. Picture

A per-SM bar strip under the Counters panel: one thin bar per SM (wrapping
for large S), height proportional to `sm_work_macs`, the ideal level as a
dashed line, idle SMs drawn hollow. A toggle shows the stream-K assignment
with split tiles marked at the bar joins. Plain SVG, no new library.

## Implementation steps

1. Pure `waves.py` in `GPU/backend/app/` with `dp_assignment()`,
   `stream_k_assignment()` and `makespans()`.
2. Tests (`tests/test_waves.py`): Σ `sm_work_macs` = `mac_total` for both
   schedules; `wave_efficiency` in (0, 1] and equal to 1 when tiles are a
   multiple of S with equal sizes; makespan_dp ≥ ideal; stream-K per-SM work
   differs by at most one unit; `split_tiles ≤ S − 1`; with T = 0 (one tile),
   wave efficiency is `1/S` in data-parallel; tensor mode scales every makespan
   by the same factor as `compute_cycles_total`.
3. Wire into `analyze()`; extend `Summary` and `types.ts`.
4. Per-SM strip component; three reading-level InfoDot texts (spec_29).
5. A lesson tour stop (spec_18): "Bigger tile, slower kernel" on H100,
   N = 64, T = 4 versus T = 8.
6. Backend suite, frontend build, GPU smoke route.

## Acceptance criteria

- Generic-128, N = 12, T = 4 reports 9 tiles, 2 waves and wave efficiency
  9/16 in data-parallel mode.
- H100-SXM, N = 64, T = 8 reports 64 tiles, 1 wave, 68 idle SMs.
- Stream-K's makespan is never worse than data-parallel by more than the
  fix-up cycles, and the chosen schedule is the faster one.
- Old responses without the new fields still render.
- The trace and its invariants in `test_engine.py` are unchanged.

## Effort estimate with reasoning

L (1 to 2 days). The arithmetic is modest, but edge tiles, the stream-K split
bookkeeping, the interaction with tensor mode and occupancy, and keeping the
existing headline numbers stable each need care and tests. The strip is a
small component.

## Risks

- The twin's trace is drawn serially per tile; a learner may expect the
  animation to show waves. Mitigation: the strip's caption says the animation
  shows one tile at a time while the numbers assume all SMs run at once, as
  spec_27 already does for two dies.
- Real stream-K implementations (and the hardware scheduler) are more
  subtle; the model is a mental model and must say so.
- Frontend work touches `Counters.tsx`, also targeted by DCI-016 and possibly
  the in-flight Visual set; sequence after them.

## Status history

- 2026-12-04: Proposed.
- 2026-12-04 20:00 ET check: still Proposed. The Visual set landed on `add-ai-factory-twins` (`aef1dbd`, merged at `41255e5`) without building this item, so any wait on it is lifted.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `GPU/backend/app/waves.py`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: Split by equal work, not the spec's rule, which lost in ragged cases. No tour stop.
