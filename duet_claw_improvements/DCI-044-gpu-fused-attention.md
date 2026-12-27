# DCI-044 Fused attention in the GPU twin: the score matrix that never leaves the chip, and when that actually saves traffic

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-05

## Summary

The GPU twin's LLM workload (`GPU/backend/app/llm.py`, spec_26) runs
attention as three separate steps: `S = Q·Kᵀ/√N` as matmuls, a softmax as a
pointwise op, then `A = P·V`. That is the textbook order, and it is the order
whose N × N score matrix a real kernel writes to memory and reads back. This
item adds a **fused** mode, the FlashAttention scheme: stream K and V through
on-chip memory in blocks, keep a running row maximum and sum (the online
softmax), and never materialise S or P. The twin's numerics stay real (the
fused output equals the unfused one to float tolerance, tested), and its books
show the honest result: the fused kernel always removes the O(N²) score
matrix from memory footprint, but it removes memory *traffic* only when the
on-chip memory per SM is large enough, and with too little it moves more
bytes than the unfused version.

## Motivation

- Attention is now the most important kernel on the GPUs the twin profiles,
  and "fuse it and keep it on chip" is the GPU twin's own lesson (spec_03
  tiling, spec_05 double buffering) applied to the kernel that matters most.
- The result is not obvious and the twin can show it with its own counters.
  With head dimension d = 128 and fp16, the traffic of the fused kernel is
  about `2·N·d·(1 + N/B_r)` elements against `4·N·d + 4·N²` for the unfused
  one, so the ratio tends to `2·B_r/d`: about 2× better with 228 KB per SM
  (B_r = 128), about 1.6× with 100 KB, and about 0.76× (worse) with 48 KB
  (computed below). The memory footprint, by contrast, drops from
  `2·N²` bytes per head (537 MB at N = 16,384) to `O(N·d)` at every size.
- Searched both branches for "flash attention", "online softmax" and
  "fused attention": none. Distinct from DCI-019 (bank conflicts),
  DCI-024 (wave quantization), DCI-029 (L2 tile order), DCI-039 (NIM's KV
  cache size) and DCI-040 (pipeline parallelism).

## Current state

All paths on `add-ai-factory-twins`; `main` has the older single-twin layout
without `llm.py`.

- `GPU/backend/app/llm.py`: `simulate_llm()` emits ops a1 to a10 per token;
  a5 `S = Q·Kᵀ/√N` (B square matmuls over cache blocks, decode) or one
  matmul (prefill), a6 `softmax_rows(scores)` as a pointwise state, a7
  `A = P·V`. `llm_intensity(n, s, dtype_bytes)` =
  `(6n + 2s) / (b·(12 + 2s))`; spec_26 notes the attention matmuls share
  their cache-block operand across rows, "which under-charges KV traffic".
- `GPU/backend/app/models.py` `GpuProfile`: SM grid, lanes, bandwidth
  (`bytes_per_cycle`), power, tensor-core rates (spec_23). It has **no
  shared-memory capacity field**; spec_03's tiling treats the tile as fitting
  by construction.
- `GPU/backend/app/engine.py` `analyze()` / `analyze_llm()`: Summary with
  bytes, MACs, intensity, regime.
- `GPU/frontend/src/components/MatrixPanels.tsx` shows the current op's
  operands; `Counters.tsx` the Summary.

## Proposed design

### Workload knob

`Workload.attention: Literal["unfused", "fused"] = "unfused"` (camelCase
`attention`, no ambiguity). Only the LLM workload reads it. Default keeps
every existing trace and digest unchanged.

### On-chip capacity in the profile

`GpuProfile.smem_bytes_per_sm: int | None`. Filled only from sources the
profile already cites (vendor architecture whitepapers) and recorded in
`GPU/sources.json`; `None` for a profile without a sourced figure, in which
case fused mode is offered with a stated illustrative 100 KB and the page says
so. Never typed from memory.

### The fused op sequence (per query block)

Block sizes from the FlashAttention paper's rule, with `M` the on-chip bytes
and `b` the element size:

```
B_c = floor(M / (4·d·b))        # K and V blocks plus Q and O blocks fit
B_r = min(B_c, d)
T_r = ceil(N / B_r)             # query blocks
T_c = ceil(N / B_c)             # key/value blocks
```

For each query block `i`: load `Q_i`; set `m = −∞`, `ℓ = 0`, `O_i = 0`;
for each key block `j`: load `K_j`, `V_j`; `S_ij = Q_i K_jᵀ/√d` (on chip);
`m' = max(m, rowmax S_ij)`; `P̃ = exp(S_ij − m')`;
`ℓ = e^{m − m'}·ℓ + rowsum P̃`; `O_i = e^{m − m'}·O_i + P̃ V_j`; `m = m'`.
Finally `O_i /= ℓ`, write `O_i`.

The trace draws each `(i, j)` as one compute state with a LOAD for `K_j, V_j`
(cost from bytes and `bytes_per_cycle`, as spec_04), and no state ever writes
S or P. The matrix panels show the running `m` and `ℓ` for the current row
block beside the partial `O_i`, which is the new thing to look at.

### The books

```
unfused_bytes = b · (4·N·d + 4·N²)        # Q, K, V in; O out; S out, S in, P out, P in
fused_bytes   = b · (2·N·d + 2·N·d·T_r)   # Q in and O out once; K, V once per query block
footprint_unfused = b · N²                 # S (P can overwrite it)
footprint_fused   = b · (B_r·d + 2·B_c·d + B_r·B_c)   # per SM, on chip
```

Worked (d = 128, fp16, computed while writing this spec):

| N | on-chip M | unfused | fused | ratio |
|---|---|---|---|---|
| 4,096 | 48 KB | 138.4 MB | 182.5 MB | 0.76 |
| 4,096 | 100 KB | 138.4 MB | 88.1 MB | 1.57 |
| 4,096 | 228 KB | 138.4 MB | 69.2 MB | 2.00 |
| 16,384 | 100 KB | 2,164 MB | 1,384 MB | 1.56 |

The table is the lesson: the ratio barely moves with N (both terms are
O(N²)), it moves with on-chip memory. The footprint row is the other half:
at N = 16,384 the unfused kernel needs 537 MB per head for S alone; the fused
one needs on-chip blocks only.

### Numerics

`online_softmax_attention(q, k, v, b_r, b_c)` in `llm.py` (pure Python,
mlp.py style). Test: equals `softmax_rows(q kᵀ/√d) · v` to 1e-9 relative
for seeded inputs, for block sizes that do and do not divide N, and with a
row whose maximum arrives in the last block (the rescale case).

### Decode as well as prefill

In decode (one query row), `T_r = 1`: fused traffic is K and V once, the
same as unfused minus the S/P round trip of `4·S·b` bytes, which is small
against the cache. The twin should say so: fusion is a prefill (and training)
win; decode stays memory-bound on the KV cache, which DCI-039 and spec_26
already teach.

## Implementation steps

1. Add `smem_bytes_per_sm` to `GpuProfile`, `types.ts` (check the camelCase
   by hand: `smemBytesPerSm`), and the profiles that have a sourced figure,
   with sources.
2. Write `online_softmax_attention()` and its numerics tests.
3. Add the fused branch to `simulate_llm()` for prefill and decode, emitting
   the `(i, j)` states with LOAD costs; keep the unfused branch unchanged.
4. Extend `analyze_llm()` with `attention_bytes`, `attention_footprint` and
   the block sizes; pin the table above in `tests/test_llm.py`.
5. Frontend: the `Attention` toggle beside `Prefill`; running `m`/`ℓ` in
   `MatrixPanels`; a two-bar bytes comparison in `Counters`.
6. A lesson tour stop (spec_18 style): "48 KB: fusion moves more bytes".

## Acceptance criteria

- Default (`unfused`) traces are byte-identical to today's for every
  existing workload (the digest checks of DCI-025, if landed, stay green).
- Fused output equals unfused output to 1e-9 relative on seeded inputs.
- No fused state writes S or P; `attention_bytes` equals the closed form.
- The table above is reproduced by `analyze_llm()` for the stated inputs.
- Every `smem_bytes_per_sm` value cites a source in `GPU/sources.json`.

## Effort estimate with reasoning

L (1 to 2 days). The numerics are short; the time goes to fitting the
`(i, j)` loop into the trace and mapping layers without breaking the
per-tile invariants (tile-aware SM mapping, monotonic `macDone`), the profile
field and its sources, and the UI for the running statistics.

## Risks

- The block-size rule is the paper's simple one; production kernels tune
  B_r and B_c, use registers, and split K across warps (FlashAttention-2 and
  later). The twin states that it models the original rule, which is enough
  to show the dependence on on-chip memory.
- `macDone` grows by more than the unfused count if the rescale work is
  counted as MACs; count only the two matmuls' MACs so the existing
  `macDone == macTotal` invariant still holds, and count the exp/rescale as
  pointwise work.

## Status history

- 2026-12-05: Proposed. Traffic table computed while writing the spec.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `GPU/backend/app/attention.py`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: No lesson-tour stop.
