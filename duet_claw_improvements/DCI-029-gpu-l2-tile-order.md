# DCI-029 An L2 cache and tile launch order in the GPU twin

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-04

## Summary

Every operand load in the GPU twin goes all the way to memory: spec_04 charges
each tile's A and B blocks at `bytes_per_cycle`, however recently the same
block was loaded. Real GPUs sit an L2 cache in between, and how much it saves
depends on the **order the output tiles are visited**. Add an illustrative,
block-granular LRU L2 to the engine and a `tile_order` choice (row-major,
column-major, grouped by G rows). The trace marks each block load as an L2 hit
(cheap) or a DRAM miss (full cost), the counters show DRAM bytes against the
compulsory minimum, and the learner discovers that with the same cache,
grouping two or four rows of tiles cuts memory traffic by 44 to 67 % where
row-major order gains nothing.

## Motivation

- Tiling (spec_03) teaches reuse inside shared memory. The next level of reuse,
  across tiles through L2, is what "swizzled" or "grouped" launch orders in
  real GEMM kernels exist for, and nothing in the twin shows it. The profile
  has only `has_l2_bus: bool`; L2 appears in `anatomy.py` as labelled
  floorplan regions (for example "L2 · 25 MB" on GH100) with no behaviour.
- Searched both branches and every GPU spec (02 to 31) and
  `future_enhancements/` for swizzle, rasterization, tile order, traversal
  order and L2 hit: none.
- Distinct from nearby items: DCI-014 counts fetches per element (a picture of
  reuse, no cache); DCI-005 autotunes tile size and double buffering, not
  order; DCI-024 is wave quantization across SMs; DCI-019 is shared-memory bank
  conflicts. This item is the only one with a cache that can hit.

## Current state

- `GPU/backend/app/engine.py`, `_simulate_serial`: loops
  `for ti ... for tj ... for tk ...`, and each `load` state costs
  `max(1, ceil(_load_bytes(...) / bpc))` with `stalled=True`. Order is fixed
  row-major; every load is a memory load. `_die_serial_cycles` and `analyze()`
  sum the same bytes.
- `GPU/backend/app/models.py`: `Bandwidth(bytes_per_cycle=8,
  macs_per_cycle=4)`, illustrative; `GpuProfile.has_l2_bus`; `Workload` has
  `tile_size`, `double_buffer`, `dtype`, and rectangular `M`, `K`.
- `GPU/frontend/src/components/Counters.tsx` shows the roofline read-out;
  `DieView.tsx` draws an L2 bus when `has_l2_bus` is true.

## The model

### Units

Work in **blocks**: one A block is a T × T slice of A at one (tile row,
k-step), one B block a T × T slice of B at one (k-step, tile column). With
`nt_m`, `nt_n` output tiles and `nk` k-steps, there are `nt_m·nk` A blocks
and `nk·nt_n` B blocks; every tile visit touches `nk` of each. The cache holds
`l2_blocks` blocks, LRU, derived from an illustrative `l2_bytes` on the
profile divided by the block size (so dtype changes capacity in blocks, as it
should).

### Orders

- `row`: today's order, (ti, tj) with tj fastest.
- `col`: tj outer, ti fastest.
- `grouped(G)`: groups of G tile rows; inside a group, tj outer and ti
  fastest. This is the standard grouped launch order of tiled GEMM kernels.

### Closed forms (for square nt × nt tiles, nk k-steps)

- No cache: misses = 2·nt²·nk (every load).
- Compulsory: misses = 2·nt·nk (each block once).
- Row-major, cache too small for all of B but large enough for one A strip
  plus one B strip: A is compulsory and B is re-read once per tile row:
  misses = nt·nk + nt·nt·nk.
- Grouped(G), cache holding G A strips plus about two B strips
  (≈ (G + 2)·nk blocks): A compulsory, B re-read once per group:
  misses = nt·nk + (nt/G)·nt·nk.

### Numbers checked while writing this spec

LRU simulation, nt = 8 tiles per side, nk = 8 (1,024 block loads uncached,
128 compulsory):

| L2 capacity (blocks) | Row-major | Column-major | Grouped G = 2 | Grouped G = 4 |
|---|---|---|---|---|
| 16 | 576 | 576 | 768 | 640 |
| 32 | 576 | 576 | **320** | 640 |
| 48 | 576 | 576 | 320 | **192** |
| 96 | 128 | 128 | 128 | 191 |

The row-major 576 and grouped 320 and 192 match the closed forms exactly
(64 + 512, 64 + 256, 64 + 128). Two further lessons fall out: grouping is
worse than row-major when the cache cannot hold the group's working set
(16 blocks), and once the cache holds nearly everything, order stops
mattering. The engine's tests pin this table.

### Cost

A hit costs `ceil(block_bytes / l2_bytes_per_cycle)`, a miss
`ceil(block_bytes / bytes_per_cycle)`. The profile gains an illustrative
`l2_bytes_per_cycle` (default 4× `bytes_per_cycle`) and `l2_bytes`
(default 0 = no L2, which reproduces today's trace exactly).

## Proposed design

- `models.py`: `Bandwidth.l2_bytes: int = 0`,
  `Bandwidth.l2_bytes_per_cycle: int = 32`; `Workload.tile_order:
  Literal["row", "col", "grouped"] = "row"`, `Workload.group_rows: int = 2`.
  Check camelCase (`l2Bytes`, `l2BytesPerCycle`, `tileOrder`, `groupRows`)
  against `types.ts` by hand, per CLAUDE.md's gotcha about embedded numbers.
- New pure `GPU/backend/app/l2.py`: `tile_order(nt_m, nt_n, order, G)` and an
  `L2` class (LRU over block keys) with `access(key) -> bool`.
- `engine.py`: `_simulate_serial` takes the order from `l2.tile_order`; each
  load splits into the A access and the B access, and the state carries
  `l2_hits` (0 to 2) and `dram_bytes` for that load; `cycle_cost` sums the two.
  Double-buffered and tensor paths get the same treatment.
- `analyze()`: `Summary.dram_bytes`, `Summary.compulsory_bytes`,
  `Summary.l2_hit_rate`; arithmetic intensity is reported against DRAM bytes,
  so the roofline point moves right when grouping helps.
- `Counters.tsx`: one line, "DRAM traffic 320 blocks (compulsory 128, no
  cache 1024)", and the hit rate. `MatrixPanels.tsx` can tint the block being
  loaded green on a hit, after DCI-014's fetch shading if that lands first.

## Implementation steps

1. `l2.py` with the orders and LRU; unit tests for the table above and the
   closed forms on square and rectangular shapes.
2. Thread the cache through `_simulate_serial`, the double-buffered path and
   tensor mode; keep `l2_bytes = 0` byte-identical to today (run the existing
   suite and DCI-025's digests if they exist by then).
3. Extend `analyze()` and `Summary`.
4. Give the real profiles an `l2_bytes` scaled to the twin's toy sizes and
   labelled illustrative; do not copy real MB figures into a model of N ≤ 64.
5. Controls for order and G; the counters line; build.

## Acceptance criteria

- With `l2_bytes = 0`, every existing test passes and traces are unchanged.
- Invariants: DRAM misses ≥ compulsory; hits + misses = total block loads;
  `mac_done` and phase rules unchanged; misses for `row` equal the closed form
  whenever the capacity condition holds.
- The table above is reproduced by the engine.
- The roofline regime can flip from memory-bound to compute-bound by changing
  only `tile_order` on a preset chosen for the lesson.

## Effort estimate with reasoning

L (1 to 2 days). The cache and orders are small, but the engine has three load
paths (serial, double-buffered, tensor) plus `analyze()` and
`_die_serial_cycles`, and every one needs the cache without changing the
no-cache trace. Preset tuning for a clear lesson takes time.

## Risks

- **Toy scale.** Real L2s hold megabytes and real kernels have many tiles in
  flight; the twin's capacity is in blocks and illustrative. Say so on the
  counter.
- **Concurrency.** Real grouped orders matter most because many SMs run
  tiles at once; this model is serial (one tile at a time, as the trace is).
  The lesson about working sets still holds; the spec text must not claim the
  measured speed-ups of real kernels.
- **Frontend timing.** `Counters.tsx` and `MatrixPanels.tsx` are inside the
  in-flight Visual set's no-touch zone; the backend can land first.

## Status history

- 2026-12-04: Proposed. LRU table and closed forms computed while writing the
  spec.
- 2026-12-04 20:00 ET check: still Proposed. The Visual set landed on `add-ai-factory-twins` (`aef1dbd`, merged at `41255e5`) without building this item, so any wait on it is lifted.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `GPU/backend/app/l2.py`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: Cache size is a workload control, not a profile field.
