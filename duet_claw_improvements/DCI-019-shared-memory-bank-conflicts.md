# DCI-019 Shared-memory bank conflicts and the one-column padding fix

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-04

## Summary

The GPU twin streams tiles through shared memory (spec_03) but treats shared
memory as free and conflict-free. Model its 32 banks: let the user store the A
tile row-major, transposed, or transposed with one column of padding, and show
the transposed layout serialising each warp's shared-memory stores 32 ways while the padded
layout, one extra word per row, gets every cycle back.

## Motivation

Bank conflicts and the `[T][T+1]` padding trick are the second thing every
CUDA course teaches after tiling, and the twin's own curriculum (spec_09,
lessons in `GPU/cuda/`) already has the learner write tiled kernels. The twin
currently teaches that tiling cuts HBM traffic (spec_04) and that double
buffering hides loads (spec_05), but a learner who transposes a tile to get
coalesced global loads, a common real move, sees no penalty here and would be
surprised by the hardware. It is also a rare case where the lesson is exact
arithmetic, not an illustrative constant: the conflict degree for a strided
access is `gcd(stride, 32)`.

## Current state

All paths on `add-ai-factory-twins` under `GPU/`; `main` has the spec_03 to 05
engine without the later specs.

- `GPU/backend/app/engine.py`: `_load_bytes` counts HBM bytes for the A and B
  tiles; compute states carry a `cycle_cost`; `analyze()` returns
  `load_cycles_total`, `compute_cycles_total`, serial and pipelined estimates.
  Nothing models shared-memory access patterns.
- `GPU/backend/app/models.py`: `GpuProfile` has `warp_size` (32) and occupancy
  limits (spec_24); `Workload` has `tile_size`, `double_buffer`, `block_size`,
  `dtype`. No shared-memory layout or bank count.
- `GPU/backend/app/occupancy.py`: limiters are threads and blocks; shared
  memory per SM is not a limiter yet.
- `GPU/frontend/src/components/Controls.tsx` describes the tile as "a T×T
  square" in shared memory (around line 415).
- Searched the GPU specs (02 to 31), `future_enhancements/` and this catalog
  for "bank conflict" and "coalesc": no match except an unrelated SSE
  coalescing note in spec_08. DCI-005 (autotuner) and DCI-014 (fetch counter)
  count HBM traffic, not shared-memory banks.

## Proposed design

### Model

Shared memory has B = 32 banks of 4-byte words; word address `w` lives in
bank `w mod 32`. A warp's request completes in as many shared-memory cycles
as the largest number of **distinct** words any one bank must serve
(identical words are broadcast for free).

For a warp reading words `w_i = base + i · s` (i = 0..31, stride s words), the
banks touched number `32 / gcd(s, 32)`, each serving `gcd(s, 32)` distinct
words, so:

```
conflict degree d(s) = gcd(s, 32)        (s ≠ 0; s = 0 is a broadcast, d = 1)
```

Where it bites in a tiled matmul. In the inner product each warp reads
`A_s[ty][k]` (one row for the whole warp: a broadcast) and `B_s[k][tx]`
(consecutive words: conflict-free), so the naive kernel is clean. The
conflicts appear when a tile is **written transposed** into shared memory, the
common trick for getting coalesced global loads of a column-major operand:
lane `tx` writes `A_s[tx][ty]`, so consecutive lanes are a whole row apart.

| Layout of the stored tile | Word stride across a warp's store | Degree for T = 32 | T = 16 |
|---|---|---|---|
| row-major (`A_s[ty][tx]`) | 1 | 1 | 1 |
| transposed (`A_s[tx][ty]`), row length T | T | 32 | 16 |
| transposed, row length T + 1 (padded) | T + 1 | 1 | 1 |

(For T = 16 a warp spans two tile rows; the model generates the real 32
addresses rather than assuming one row, which is why the brute-force count is
the source of truth.)

Element size: fp32 is one word per element; fp16 and bf16 pack two elements
per word, so the word stride is `ceil(s_elements / 2)` and two lanes sharing a
word are a broadcast; fp64 takes two words, which the model treats as two
half-warp phases (state this as a simplification). fp4 and fp8 follow the same
packing rule.

The exact degree is cheap to compute by brute force (map 32 addresses to
banks, count distinct words per bank), so the engine computes it that way and
the tests check it against `gcd`, which keeps the formula honest for odd
strides and packed dtypes.

### Engine and data

- `Workload.smem_layout: Literal["row", "transposed", "transposed_padded"] =
  "row"`. The default reproduces every existing trace exactly.
- `GpuProfile.smem_banks: int = 32`, `smem_bank_bytes: int = 4`.
- Pure `bank_conflict_degree(addresses) -> int` and
  `tile_access_degree(layout, tile_size, dtype, banks) -> int` in a new
  `GPU/backend/app/smem.py`.
- Each load state's store into shared memory costs `d` times its conflict-free
  shared-memory cycles, added to that state's `cycle_cost`; `analyze()`
  gains `smem_conflict_degree`, `smem_replay_cycles` (extra cycles) and
  `smem_bytes_per_tile` (padding adds T × 4 bytes per tile).
- The roofline is unchanged (bank conflicts do not move HBM bytes); the
  serial and pipelined cycle estimates include the replays, so with double
  buffering (spec_05) the replays hide behind compute only while the load side
  stays shorter. That interaction is part of the lesson.

### Frontend

- A "Shared-memory layout" control beside tile size, three options.
- A 32-cell bank strip under the die for the current load state: each cell
  shows how many distinct words that bank serves this step; the transposed
  layout lights one bank 32 deep, padding spreads it flat.
- The Counters panel shows "conflict ×d" and the replay cycles.

## Implementation steps

1. `smem.py` with the brute-force degree and the layout address generators;
   tests against `gcd(s, 32)` for every stride 1 to 64, broadcast, and each
   dtype's packing.
2. Add the fields to `Workload`, `GpuProfile` and `Summary`; check camelCase
   keys by hand against `GPU/frontend/src/types.ts` (`smemLayout`,
   `smemBanks`).
3. Apply the degree to the load states' `cycle_cost` in `simulate()` and to
   `analyze()`'s totals.
4. Invariant tests: `row` and `transposed_padded` give identical
   `macDone`, phase order and cycle totals to today's traces; `transposed`
   never changes `macDone` or HBM bytes, only cycles; the degree is between 1
   and 32; energy (spec_25) rises with replays.
5. Controls option, bank strip, counter line; copy at three reading levels.
6. Optional: a CUDA lesson in `GPU/cuda/` that measures the same three layouts
   on the learner's GPU and posts the ratio, in the spec_15 measurement style.

## Acceptance criteria

- With `smem_layout` unset every existing GPU test passes unchanged.
- At T = 32, fp32, transposed: degree 32; padded: degree 1; the padded trace's
  cycles equal the row-major trace's.
- At T = 16, fp16, transposed: the degree matches the brute-force count and is
  documented in the test.
- The bank strip and the counter agree with `Summary.smemConflictDegree`.
- The root `pytest` and the GPU frontend build pass.

## Effort estimate with reasoning

L (1 to 2 days). The arithmetic is small, but it touches the engine's cycle
accounting, the analyzer, power, double buffering and the compare pane, each
of which has pinned tests, plus a new control and a new strip. The packed
dtypes need care to stay exact.

## Risks

- Real GPUs have extra rules (64-bit and 128-bit access modes, some
  architectures' broadcast details). Keep the model to 32-bit words and say so
  in copy; the lesson (stride, gcd, padding) holds across them.
- `GPU/frontend/src/` is in the in-flight Visual set's no-touch zone; do the
  backend first.
- Padding increases shared memory per block; if shared memory becomes an
  occupancy limiter later (spec_24), the padded layout's cost should show
  there too.

## Status history

- 2026-12-04: Proposed.
- 2026-12-04 20:00 ET check: still Proposed. The Visual set landed on `add-ai-factory-twins` (`aef1dbd`, merged at `41255e5`) without building this item, so any wait on it is lifted.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `GPU/backend/app/smem.py`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: Bank count and width are constants, not profile fields.
