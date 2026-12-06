# DCI-040 Pipeline-parallel training step on two dies: microbatches, the bubble and the slow stage

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-05

## Summary

The GPU twin's two-die mode (spec_27) runs one plain matmul split by rows,
and refuses `mlp_step` with `gpus=2` because "sharding a chained workload is
pipeline parallelism, deliberately out of scope". This item builds that
deferred lesson: layer 1 of the spec_06 MLP lives on die 0 and layer 2 on
die 1, the batch is cut into m microbatches, activations cross the NVLink
strip forward and gradients cross it back, and the trace is scheduled as
GPipe or 1F1B. It teaches three things with exact, testable numbers: the
pipeline bubble shrinks as 1/(m + 1); the slower stage, not the die count,
caps the speedup (here at 5/3, not 2); and smaller microbatches pay for the
smaller bubble with more weight reloads and lower arithmetic intensity.

## Motivation

- Spec_27 §4 lists "tensor/pipeline parallelism" as deferred, and its
  implementation notes record the 422 for chained workloads. The model
  already has every piece the lesson needs: rectangular matmuls (spec_22),
  a per-op chain (spec_06's `simulate_mlp`), two dies with a link and an
  exchange phase (spec_27), a per-SM Gantt (spec_10) and a power ledger
  (spec_25).
- The MLP's five matmuls split unevenly across two layers: die 0 holds f1
  (`Z1 = X·W1`) and b3 (`dW1 = Xᵀ·δ1`); die 1 holds f3 (`Z2 = A1·W2`), b1
  (`dW2 = A1ᵀ·δ2`) and b2 (`δ2·W2ᵀ`). Two matmuls against three. That
  imbalance is the real-world lesson most pipeline explanations skip.
- No item or spec overlaps: DCI-012 is data-parallel stragglers across a
  fleet, DCI-024 is wave quantization across SMs on one die, DCI-029 is L2
  and tile order. `pipeline`, `microbatch` and `bubble` appear in no engine
  on either branch.

## Current state

All paths on `add-ai-factory-twins` under `GPU/`; `main` has none of
spec_06 onward.

- `GPU/backend/app/models.py` `Workload`: `gpus: int = Field(default=1,
  ge=1, le=2)`; the `_mlp_stays_square` validator raises for
  `kind in ("mlp_step", "llm_decode") and gpus > 1`; `m` and `k_dim` accept
  0 or 2 to 64.
- `GPU/backend/app/mlp.py` `simulate_mlp(...)`: chains `engine.simulate()`
  per op, strips bookends, restamps cycle and MAC counters, adds
  `op_index/op_name/step_index`; real numerics (losses fall).
- `GPU/backend/app/engine.py`: `_build()` per die (spec_27), the
  `exchange` phase with `cycle_cost = max(1, ceil(bytes / link.bytes_per_cycle))`,
  `analyze()` returning the Summary.
- `GPU/frontend/src/components/GanttStrip.tsx` (117 lines): per-SM bars for
  live runs (spec_10); `DieView.tsx` already paints two dies with a link
  strip.

## Proposed design

### Partition and schedule

- Stage 0 (die 0): f1, relu, mask, b3. Stage 1 (die 1): f3, loss, b1, b2.
- Microbatch j is rows `[j·N/m, (j+1)·N/m)` of X and Y. N/m must be a whole
  number of at least 2 (spec_22's minimum M), so m divides N and m ≤ N/2.
- Per microbatch, two exchanges over the link: forward `A1_j` and backward
  `G_j = δ2_j · W2ᵀ`, each (N/m)·N elements, costed exactly like spec_27's
  exchange: `max(1, ceil((N/m)·N·dtype_bits/8 / link.bytes_per_cycle))`.
- Gradients accumulate across microbatches (`dW = Σ_j dW_j`); the SGD
  update runs once per step after the last backward on each die.
- Two schedules, chosen by `pipeline: "gpipe" | "1f1b"`:
  GPipe runs all forwards then all backwards; 1F1B runs one warm-up forward
  then alternates. With two stages they have the same makespan; they differ
  in how many microbatches' activations die 0 must hold (m for GPipe, at most
  2 for 1F1B), which the trace reports as `stash_bytes`.

### The arithmetic it pins

With stage costs per microbatch s₀ and s₁ (forward plus backward, from the
engine's own cycle costs), the two-stage pipeline's makespan is

```
T_pipe = (s₀ + s₁) + (m − 1)·max(s₀, s₁) + exchanges          (both schedules)
T_serial = m·(s₀ + s₁)                                        (one die, same microbatches)
bubble = 1 − m·(s₀ + s₁) / (2·T_pipe)                         (idle share of the two dies)
```

Idealized (compute-bound, every matmul costing the same per row, no
exchange), s₀ = 2u and s₁ = 3u per microbatch, so

```
speedup(m) = 5m / (3m + 2)        → 1.00, 1.25, 1.43, 1.54 for m = 1, 2, 4, 8;  limit 5/3
balanced stages (s₀ = s₁): speedup = 2m/(m + 1), bubble = 1/(m + 1)
```

The real engine numbers will sit below these, because each microbatch
reloads W1 or W2 tile by tile under spec_04's bandwidth model: weight
traffic grows about m-fold while compute stays fixed, so arithmetic
intensity falls with m. The tests pin the idealized formula on a
compute-bound configuration and pin the direction on a memory-bound one
(more microbatches, more bytes per MAC).

### Correctness invariant

The weights after one pipelined step equal the weights after one
`gpus=1` step to within 1e-9 relative (sum order differs), and the reported
loss is identical. This is the test that says the pipeline changed the
schedule, not the training.

### Data model

- `Workload` gains `pipeline: Literal["gpipe", "1f1b"] | None = None` and
  `microbatches: int = 1`; the validator allows `mlp_step` with `gpus=2`
  only when `pipeline` is set and `n % microbatches == 0` and
  `n // microbatches >= 2`; `llm_decode` stays refused.
- `SimState` gains `microbatch: int | None` and `stage: int | None`; the
  `exchange` phase gains `direction: "fwd" | "bwd"`.
- `Summary` gains `pipeline_speedup`, `bubble_fraction`, `stash_bytes`,
  `stage_cycles: [s₀, s₁]`.

### Algorithm

New pure module `GPU/backend/app/pipeline.py`:

```python
def partition(n, m) -> list[tuple[int, int]]          # row ranges
def stage_ops(stage) -> list[str]                     # op names per stage
def schedule(m, kind) -> list[tuple[int, int, str]]   # (stage, microbatch, "F"|"B") in issue order
def makespan(stage_costs, m, exchange_cost) -> int    # the formula above, on engine costs
def simulate_pipeline(profile, workload) -> tuple[list[SimState], Summary]
```

`simulate_pipeline` builds each op with `engine.simulate()` at
M = N/m (unchanged engine), interleaves the two dies' states in schedule
order exactly as spec_27 interleaves its dies (one logical trace, two die
views), and stamps the exchanges. Numerics reuse `mlp.py`'s helpers on row
slices.

### What the reader sees

- The two-die view shows which microbatch each die is on; idle stretches
  dim the die, which is the bubble made visible.
- A small timeline under the dies (reusing `GanttStrip.tsx`'s bar drawing,
  with stages as rows and microbatches as coloured blocks) shows warm-up,
  steady state and drain. This reuse is the one frontend addition.
- Counters: bubble %, speedup against one die, stash bytes, exchange cycles.

## Implementation steps

1. Write `GPU/spec_32_pipeline_parallel.md` from this item (house style),
   including the 1e-9 weight-equality invariant and the idealized table.
2. Write `pipeline.py` with `partition`, `schedule` and `makespan` and their
   tests (both schedules, m in {1, 2, 4}, the 5m/(3m + 2) formula).
3. Write `simulate_pipeline`; pin weight equality against `simulate_mlp`,
   MAC conservation (Σ per-die MACs = 5·N³ per step plus nothing else), and
   phase order per die.
4. Relax the validator for the pipelined case only; keep every existing
   `gpus=1` and `gpus=2` plain-matmul trace byte-identical.
5. Controls: a "Pipeline" toggle and microbatch picker, shown only for
   `mlp_step` on profiles with a link; counters and the timeline.
6. A lesson tour stop (spec_18 format) on "why two dies give 1.4×, not 2×".

## Acceptance criteria

- `simulate_pipeline` weights match `simulate_mlp` within 1e-9 relative
  after one step, for both schedules and m in {1, 2, 4} at N = 8.
- With m = 1 the pipelined makespan equals s₀ + s₁ + exchanges (no overlap
  possible); bubble is 50 % for balanced costs.
- On a compute-bound configuration, the measured speedup is within 2 % of
  `makespan()`'s prediction, and below 5/3 for every m.
- `stash_bytes(gpipe) ≥ stash_bytes(1f1b)` with equality only at m ≤ 2.
- Bytes moved per MAC rise with m on a memory-bound configuration.
- Every pre-existing GPU test passes unchanged; engine stays AST-clean (no
  timers or IO), the clock stays in `App.tsx`.

## Effort estimate

L (1 to 2 days). The engine, rectangular matmuls and two-die interleaving
exist; the work is the schedule, the row-sliced numerics with gradient
accumulation, the validator change and one reused timeline. The exact-
equality test will take the most care.

## Risks

- Tiny N limits m: at the twin's usual N = 8, m ≤ 4. Pick a default that
  shows the lesson (N = 16, m = 4) and say why in the control's help text.
- Interleaving two dies into one trace can make the cursor look serial; reuse
  spec_27's caption ("one logical trace, two die views").
- A third stage would be tempting; the 5/3 cap is the lesson, so keep two.

## Status history

- 2026-12-05: Proposed. Checked `GPU/spec_06`, `spec_22`, `spec_27` (its §4
  and implementation notes), `models.py`'s validator, `mlp.py`,
  `GanttStrip.tsx`, DCI-012, DCI-024 and DCI-029. The idealized speedups are
  computed from the stage split above.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `GPU/backend/app/pipeline.py`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: No smoke route (a browser script checks it). No tour stop.
