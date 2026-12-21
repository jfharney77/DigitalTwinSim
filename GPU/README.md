# GPU

The GPU digital twin: a matmul simulator, a die-anatomy page, live CUDA
co-browsing and guided lessons. How it is built and what its tests enforce is
in [`CLAUDE.md`](CLAUDE.md); the design is [`initial_spec.md`](initial_spec.md)
and the numbered `spec_NN_*.md` files.

## Photographs

The die-anatomy page shows photographs of real parts. Each is a local file
under `frontend/public/photos/`, fetched from Wikimedia Commons and locked by
`scripts/fetch_images.py` (the repo's [image pipeline](../docs/IMAGE_PIPELINE.md)).
Nothing is hotlinked. The manifest is [`images.json`](images.json), the record
of source, licence, author and hashes is [`photos.lock.json`](photos.lock.json),
and the credits are collected in [`IMAGE_CREDITS.md`](../IMAGE_CREDITS.md).

Licences were read from the Commons API on 2026-11-27.

| Image | Shown on | Credit |
|---|---|---|
| `gp100-package` | HBM stacks (GH100, GA100, GB200, GB300, MI300X) | FritzchensFritz · CC0 · Wikimedia Commons |
| `ad102-die` | AD102 die, its L2 and compute regions | Fritzchens Fritz · CC0 · Wikimedia Commons |
| `navi22-die` | Navi 31 shader engines (a Navi 22 die standing in) | FritzchensFritz · CC0 · Wikimedia Commons |
| `rx7900xtx-card` | Navi 31 as a whole | Geni · CC BY-SA 4.0 · Wikimedia Commons |
| `rtx3060-gddr6-board` | GDDR PHYs (AD102, GB202) | Inobump · CC0 · Wikimedia Commons |
| `h100-card` | GH100 as a whole | 极客湾Geekerwan · CC BY 3.0 · Wikimedia Commons |
| `h100-nvlink-connectors` | NVLink regions | 极客湾Geekerwan · CC BY 3.0 · Wikimedia Commons |
| `gb200-board` | GB200 and GB300 packages | 极客湾Geekerwan · CC BY 3.0 · Wikimedia Commons |

### Two photographs removed

The page used to hotlink ten images. Two were not brought across, and the
regions that showed them now show the schematic alone:

- **The GA100 die shot** (Commons file "GA100 Die Shot.jpg"), formerly on the
  GA100 and GH100 compute clusters and the GA100 L2 blocks. Commons tags it
  CC BY 3.0 with the author unknown and no permission on record, and names a
  Kurnal Insights page as its source. That page reads "© 2026 Kurnal Insights ·
  All rights reserved". A licence tag its own source contradicts is not a
  licence.
- **The A100 card image** (Commons file "Nvidia Tesla A100.png"), formerly the
  GA100 die's headline photo. Commons tags it CC BY-SA 4.0, but the stated
  author is Nvidia, the stated source is an nvidia.com marketing page, and the
  permission field is empty. Nothing shows NVIDIA released it under that
  licence.

Both tags are on the pipeline's allow-list, so the script alone would have
accepted them; they were declined by reading the pages. `images.json` lists
them under `declined` so they are not added again without new evidence. No
openly licensed GA100 die shot or A100 photograph was found on Commons to
replace them (searched 2026-11-27: "Nvidia A100", "GA100", "Nvidia DGX A100").

## Lane afterglow (DCI-003)

On the simulator page a lane keeps a fading glow for a few steps after it
finishes work, so the die shows where work has just been as well as where it is
now. The "Trail" button under the legend turns it on and off. It starts on,
unless the browser reports `prefers-reduced-motion: reduce`, and an explicit
choice is saved with the other simulator settings (`twin.simSettings.trail`).

The glow is a drawing aid computed in the frontend from the trace the backend
already sent. It adds no request, no response field and no engine state.

For cursor `c`, lane `i`:

    heat[i] = max over states s in (c - W, c] where lane i was not idle
              of decay^(c - s)

Since `decay < 1`, the maximum is always the most recent such state, so the
code stores one integer per lane (the index of the last state in which the lane
was busy) and reads the heat as `decay^(c - last)`, or 0 when that state is
`W` or more steps back. Advancing the cursor by one only overwrites the lanes
busy in the new state; any other move recomputes from the last `W` states.
Both paths give the same numbers, so scrubbing back to a step shows the glow
that playing forward to it showed.

- `W = 8` states and `decay = 0.6` (`frontend/src/laneHeat.ts`). These are
  drawing constants chosen by eye inside the ranges the spec gave (6 to 10
  states, about 0.6). They are not model outputs and the page quotes neither.
- A lane that is idle now and has heat above zero gets an overlay in the colour
  of what it last did, at opacity equal to its heat (0.6 one step later, 0.36
  after two, about 0.03 at the edge of the window). A busy lane gets no
  overlay: the current state always wins.
- In the per-SM aggregate view (dies above 512 lanes) each SM's activity bar
  keeps a ghost as wide as the most lanes that SM had busy at once inside the
  window, at an opacity equal to its hottest lane's heat. The detail strip
  glows lane by lane.
- With two GPUs, each die's heat counts only the states that paint that die.
- With the trail off, `DieView` receives `heat = null` and emits no extra
  element.

What it does not show: time. One step of age is one trace state, and a stalled
load that the playback clock dwells on is still one state.

Tests: `cd GPU/frontend && node --test tests/laneHeat.test.mjs` (the definition
checked by brute force, forward play equal to a jump at every cursor, the
window edge, a tile's glow confined to its SM, two dies, and a cost bound at
160 SMs).

## Roofline chart (DCI-016)

The Roofline card in the simulator's Counters panel draws the roofline it used
to describe only in words. Both axes are log2: x is arithmetic intensity I
(MACs per byte), y is attainable throughput P (MACs per cycle). Units are the
profile's illustrative ones, never FLOP/s.

    P(I) = min(C, B x I)      C = effective MACs per cycle, B = bytes per cycle
    ridge = C / B             (summary.ridgePoint, already x tensor multiplier)

- **Roofs.** A solid polyline up the memory roof to the ridge, then flat. The
  compute roof in force is read back as `ridgePoint x bytesPerCycle`, so the
  chart never recomputes `effective_macs_per_cycle`. In tensor mode the scalar
  roof (`bandwidth.macsPerCycle`) stays as a dashed line.
- **Dots.** The filled dot is the workload at `(I, P(I))`, coloured by regime.
  It lies on the sloped part exactly when `I < ridge`, which is the same test
  `analyze()` uses for `regime`. The hollow dots come from the backend:
  `Workload.roofline = true` asks for `Summary.tilePoints`, which
  `engine.roofline_points()` builds by calling `analyze()` once per tile size
  T = 1..N. Tile sizes with the same `ceil(N/T)` share an intensity and one
  dot, labelled `T=4-7`. For a square byte-aligned matmul,
  `bytes = 2 N^2 b ceil(N/T)`, so `I = N / (2 b ceil(N/T))` (pinned in
  `test_bandwidth.py`). fp4 rounds each load up to whole bytes, so its sweep
  can wobble by a few bytes between neighbours; it is drawn as the engine
  computes it.
- **Frame.** Fixed for a die and workload shape: x from half the smallest
  intensity to four times the furthest ridge the die can reach (scalar ridge x
  largest tensor multiplier), y from the roof at that left edge to twice the
  highest compute roof. Neither the tile slider nor the tensor switch rescales
  it, so tiling slides the dot and tensor mode moves only the ridge.
- **LLM decode.** Tile size does not change decode's per-token bytes, so decode
  gets no sweep. The filled dot is the token being decoded (`llm.intensity`),
  with the last four tokens as a fading trail and a square for the whole run.
  The dot's regime uses the same `intensity < ridge` test as the "regime (this
  token)" read-out, so both flip on the same token.
- **Old responses.** A summary without `tilePoints` draws the roofs, the ridge
  and one dot. `tilePoints` is omitted from the wire unless requested, so
  every earlier response is byte-identical (`test_default_digests.py`).

Not drawn: the spec_15 "measured" memory roof. The `stream_gbps` measurement is
in GB/s on whatever GPU ran lesson 06, and the profiles carry no clock or GB/s
figure to convert it into bytes per cycle of the selected die. Drawing it would
invent that conversion, so the measurement stays a text line under the chart.

Tests: `test_bandwidth.py` (the sweep against `analyze()`, the closed form, on
or under the roof, tensor mode, the wire), and
`cd GPU/frontend && node --test tests/roofline.test.mjs` (frame stability, the
roof's bend, log spacing, grouping and labels).

## Operand fetch counts (DCI-014)

The A and B panels shade each element by how many times it has crossed from
memory so far, and the line under the panels states the count for the current
tile size and the count with no reuse. Everything is replayed in the browser
from the existing trace (`frontend/src/fetchCounts.ts`); the wire is unchanged.

- A tile pair is one (tileRow, tileCol, kTile): the A block rows x k and the
  B block k x cols. It is counted whenever a load or compute state carries a
  pair different from the last one counted. Serial runs count it at its LOAD
  state. Double-buffered runs load every pair after the first behind the
  previous pair's compute, with no state of its own, so it is counted at its
  first compute state, when the data has to be in fast memory.
- At `done` each A element has been fetched once per column tile of C,
  ceil(N/T) times, and each B element once per row tile, ceil(M/T) times. One
  tile gives 1; no reuse (T = 1) gives N for A and M for B. Double buffering
  changes when a tile arrives, not how often.
- `backend/tests/test_fetch_counts.py` replays the same rule in Python over the
  engine's traces (square, ragged, rectangular, serial and double-buffered) and
  checks that the fetched bytes equal the bytes spec_04 charges (`analyze()`'s
  `bytes_moved`, per-load rounding included for fp4).
- `frontend/tests/fetchCounts.test.mjs` tests the TypeScript helper
  (`node --test tests/fetchCounts.test.mjs`).
- The tint mixes `--mem-active` into the cell colour up to 50%, scaled against
  the finished run's largest count so it deepens as the run goes on.

## Best setting: the autotuner (DCI-005)

`POST /api/tune` (same body as `/api/simulate`, matmul only) searches tile
size x double buffering x execution for one matmul on one die and returns
every configuration, the winner per objective, the cycles-against-energy
Pareto front, a plain-words reason for each winner, and what it skipped. The
"Best setting" panel under the controls draws the search as a log-log scatter;
a click on a point, the two "Use" buttons, or the list loads a configuration
into the player.

- Search space (`app/tune.py`): tile 0 (whole matrix) and every T from 1 to
  max(M, K, N) - 1, ragged edges included; serial and double-buffered; cuda,
  plus tensor when the die declares the workload's dtype (otherwise reported
  as skipped). The dtype, shape and block size are the reader's: changing
  precision changes the numbers computed, not just the schedule. Two-GPU runs
  are not searched.
- Cycles are the Counters panel's figure: `serialCycles` with double buffering
  off, `pipelinedCycles` = first load + max(compute, load - first load) with it
  on. Energy is the spec_25 ledger the run would report (`energyJoules`,
  Σ watts x cycle cost over the trace). `tune.ledger()` evaluates that sum in
  closed form per tile shape, because a T = 1 trace at N = 64 has about 270k
  states; `tests/test_tune.py` checks it against the real trace's ledger on 68
  runs and checks every winner against a brute-force search that builds traces.
- Why the answer moves between dies: serially, bigger tiles always win here
  (fewer bytes, same compute). Double-buffered, the first load cannot be
  hidden, so a smaller tile shortens it, until the later loads stop fitting
  behind compute. Where that falls depends on bandwidth against MAC rate: at
  N = 64 fp32 the 8-SM teaching die wants 4x4 tiles, H100 8x8 and the RTX 4060
  Laptop 16x16 (pinned in the tests). The tile-size info text used to say the
  whole matrix is always best; it now says that holds only with double
  buffering off.
- Energy is billed on the trace's ledger clock (one cycle per compute state),
  which is not the Counters' cycle clock; that split predates the tuner, so
  the fastest and the least-energy settings can differ for reasons of
  bookkeeping as well as physics. The units of both are illustrative.
- `analyze()` now sums load bytes per tile shape (each dimension has at most a
  full and a ragged span) instead of walking every tile triple: the same
  integers (`test_grouped_byte_sum_equals_the_tile_walk`, default digests
  unchanged), and a T = 1 analysis at N = 64 drops from about 0.1 s to
  microseconds. The whole search answers in about 0.1 s on MI300X at N = 64.
- Not built: the spec's lesson-05 tour step that runs the tuner (the lesson
  tours replay recorded CUDA sessions; a tuner step would need tour data and
  test changes of its own).

## Shared-memory bank conflicts (DCI-019)

A "Shared-memory layout of the A tile" control (row-major, transposed,
transposed and padded by one word), a 32-bank strip under the die, and two
Counters lines (conflict degree, replay cycles). The default, row-major,
reproduces every earlier trace and summary byte for byte.

- Model (`app/smem.py`, pure): 32 banks of 4-byte words; a warp request costs
  the most distinct words any bank serves (repeats are a broadcast). The
  thread block is T x T, thread (ty, tx) has linear id ty*T + tx, warps are
  32 consecutive ids. Row-major stores A[ty][tx] at ty*L + tx; transposed
  stores A[tx][ty] at tx*L + ty, where L is T, or T plus one word (32/bits
  elements) when padded. Element to word is elem*bits // 32. The degree is
  counted from those 32 real addresses; tests check the counter against
  gcd(stride, 32) for every stride 1 to 64.
- Only the A-tile store is charged: B's stores are row-major and the inner
  product's reads (A_s[ty][k] a broadcast, B_s[k][tx] consecutive) are clean in
  every layout. 32-bit access mode only.
- Cost: each load state's `cycleCost` gains Σ over the store's warps of
  (degree - 1). No HBM byte moves, so intensity, the ridge and the roofline are
  unchanged. `analyze()` adds the replays to the load side, so serial cycles
  rise by exactly `smem.replayCycles` and double buffering hides them only
  while compute stays longer. Energy rises with them, because a replay is
  billed at its load state's watts (a simplification: HBM is not streaming
  during a replay). `tune.ledger()` includes them.
- What the arithmetic shows, pinned in `tests/test_smem.py`: at T = 32 fp32,
  transposed is 32-way and padded is conflict-free, and the padded trace equals
  the row-major trace. One word of padding is the fix when a warp is one tile
  row (T = 32 or 64, every dtype). It is not always: at T = 16 fp32 a warp
  spans two rows and padding leaves a 2-way conflict (down from 8); at T = 31
  the unpadded stride is already odd and clean, and padding makes it 32,
  31-way.
- `Summary.smem` (`layout`, `banks`, `conflictDegree`, `replayCycles`,
  `storeStrideElements`, `bytesPerTile`, `bankLoads`) is present when the layout
  is not row-major or the request sets `banks: true` (the page always does);
  otherwise it is left off the wire like `tilePoints`.
- Deviation from the spec: the bank count and width are constants in
  `smem.py`, not `GpuProfile` fields, because every profile in the twin has
  32 banks of 4 bytes (NVIDIA SMs and AMD CDNA LDS alike) and new profile fields
  would change every echoed profile. The optional CUDA lesson is not built.

## Work per SM: wave quantization and stream-K (DCI-024)

`analyze()` charges compute as `macTotal / effectiveMacsPerCycle`, as if the
work spread over every SM, while the mapping puts each output tile on one SM.
With `waves: true` (the page always sends it) a matmul on one die also returns
`summary.waves` from `app/waves.py`, and a "Work per SM" panel draws one bar
per SM (dashed: the even share; hollow: SMs with no tile) with a toggle to the
stream-K assignment.

- Data-parallel: tile index mod S, work_s = Σ m·n·K over its tiles, makespan =
  ceil(max work_s / (eff_macs / S)). Wave efficiency = (macTotal / S) / max
  work_s: 9/16 for Generic-128 at N = 12, T = 4 (9 tiles, 2 waves); 64/132 for
  H100 at N = 64, T = 8 (64 tiles, 1 wave, 68 idle SMs). Both are pinned.
- Stream-K: units are one K-step of one tile, cut into S contiguous runs of
  nearly equal MACs (a unit goes to the SM whose MAC share it starts in). The
  spec's draft said runs of ceil(U / S) units; tried first, that starves the
  last SMs and lost to data-parallel by up to about 250 cycles in ragged cases, so
  it was replaced. A tile split over p SMs costs p - 1 fp32 partials written
  and read back: fix-up = max over split tiles of ceil(partials·m·n·8 /
  bytes_per_cycle). The launch uses the shorter schedule.
- Tested: Σ work = macTotal for both schedules; efficiency in (0, 1], 1 for
  equal tiles filling whole waves, 1/S for one tile; makespan ≥ the even
  spread; split tiles ≤ S - 1; no stream-K SM exceeds the even share by more
  than one unit; stream-K's compute never loses to data-parallel when units
  are equal (T divides every dimension) and by at most one unit when they are
  ragged; tensor mode scales every makespan by the tensor multiplier and
  leaves the fix-up alone; block size (occupancy) changes nothing.
- The headline `serialCycles` / `pipelinedCycles` are unchanged; the
  waves-aware `serialCyclesWaves` / `pipelinedCyclesWaves` use the shorter
  makespan in place of compute. The trace and the animation are unchanged: the
  caption says the animation shows one tile at a time while these numbers
  assume all SMs run at once. Chained workloads (mlp_step, llm_decode) and
  two-GPU runs leave `waves` off, since it describes one matmul on one die.
- Not built: split-tile marks at the bar joins (the panel states the count of
  split tiles and the fix-up instead), and the "Bigger tile, slower kernel"
  lesson-tour stop. On H100 at N = 64 the waves-aware double-buffered figure
  is 32768 cycles at T = 4 and 16992 at T = 8, so that particular pair does not
  show a bigger tile being slower once loads are counted.

## L2 cache and tile order (DCI-029)

Controls for an illustrative L2 (capacity in operand blocks, 0 = none) and the
order output tiles are visited (row by row, column by column, grouped G rows).
With a cache, the Counters show memory traffic in blocks against the
compulsory minimum and the no-cache count, the hit rate, and whether the
current load's A and B blocks came from L2 or memory. Row order with no cache
is the earlier trace exactly; with no cache only the visit order changes.

- Model (`app/l2.py`, pure): a block is A's slice at one (tile row, k-step) or
  B's at one (k-step, tile column); a tile visit touches A(ti, tk) then
  B(tk, tj) for each k-step; least recently used out first. A hit streams at
  4x `bytesPerCycle` (illustrative) and moves no memory bytes; each of the two
  blocks of a load is costed separately, so with a cache a load costs
  max(1, ceil(A bytes / rate)) + max(1, ceil(B bytes / rate)).
- `analyze()` with a cache: load cycles are the per-load sum the serial trace
  charges, the double-buffered prologue is the cold first load, and arithmetic
  intensity is MACs per memory byte, so the roofline point and the regime
  move. `bytesMoved` stays the bytes loaded into shared memory (DCI-014's sum);
  `summary.l2.dramBytes` is what crossed from memory.
- `tests/test_l2.py` reproduces the spec's LRU table exactly (nt = nk = 8; at
  16 blocks grouped G = 2 is worse than row order, 768 against 576; at 48
  blocks G = 4 needs 192; at 96 blocks G = 4 needs 191, one more than the
  others), the closed forms, and the regime flip: RTX-4060-Laptop, N = 64,
  T = 8, fp32, 48 blocks is memory-bound row by row (576 block misses,
  intensity 1.78 against a ridge of 2) and compute-bound grouped by 4 (192
  misses, 5.33).
- Deviations: capacity is a workload control in blocks, not an `l2_bytes`
  profile field, so no profile and no default trace changes and the reader can
  explore capacity directly (the cost: a dtype change does not change capacity
  in blocks). Per-load hits ride in `summary.l2.loadHits` rather than new
  SimState fields. Two-GPU runs and the tuner use row order with no cache (the
  tuner says so). The trace is serial, one tile at a time; real grouped orders
  matter most because many SMs share L2 at once, so no real-kernel speed-up is
  claimed. MatrixPanels does not tint hits.

## Pipeline-parallel training step on two dies (DCI-040)

For `mlp_step` on a die with a link (H100-SXM, B300), a "Pipeline across two
dies" control (off, GPipe, 1F1B) and a microbatch picker. Layer 1 runs on die
0, layer 2 on die 1; the batch is cut into m microbatches of N/m rows (at
least two). The two-die view from spec_27 shows which die is working, and a
"Pipeline" panel draws the schedule (F, S, B, U blocks per die on the
schedule's clock, the current block outlined) with the speedup against one
die, the bubble, stash bytes and the link transfer.

- `app/pipeline.py` (pure): `partition`, `schedule` (die 0's issue order for
  GPipe and 1F1B; die 1 runs S1 in order), `stash_microbatches`, `makespan`
  (an event-driven list schedule over the two dies and a full-duplex link) and
  `simulate_pipeline`. Every matmul is `engine.simulate()` at its own shape:
  Z1, Z2 and δ2·W2ᵀ at r x N x N, dW1 and dW2 at N x r x N. Each transfer is
  r·N elements costed like spec_27's exchange.
- Numerics: row-sliced forward and backward, gradients summed over
  microbatches, one SGD update per die per step. Pinned: the weights after a
  step equal spec_06's one-die step within 1e-9 relative, and the loss is the
  same, for both schedules and m in {1, 2, 4}.
- The arithmetic: with idealized costs (F0 = B0 = u, S1 = 3u, free transfers)
  `makespan()` gives 3um + 2u, speedup 5m / (3m + 2): 1.00, 1.25, 1.43, 1.54
  at m = 1, 2, 4, 8, capped at 5/3 by the slower stage. Balanced stages give
  2m / (m + 1) and a bubble of 1 / (m + 1). The spec's closed form
  (s0 + s1) + (m - 1)·max(s0, s1) is exact for the idealized case but not in
  general (when stage 0 is the slower one, GPipe finishes sooner than it
  says), so the read-out uses the event schedule on the engine's own op costs.
- On engine costs the speedup sits below the idealized one: at m = 1 it is
  below 1 (two transfers, no overlap), and it rises with m while staying under
  5/3. Each microbatch reloads the weights, so bytes per MAC rise with m.
  Stash: GPipe holds m microbatches of X and Z1 on die 0, 1F1B at most two.
- The headline Counters figures stay one die's (`analyze_mlp`); the energy
  ledger closes over the interleaved trace, transfers included. Microbatch and
  die per op ride in `summary.pipeline.timeline` (state index ranges), not as
  new SimState fields. The animation plays the two dies' states one at a
  time, as spec_27's does; the panel says so.
- Not built: `spec_32_pipeline_parallel.md` (this section and the module
  docstring carry the design), a smoke route (the panel needs the workload set
  to mlp_step with a pipeline, which a smoke manifest cannot do; a browser
  script checks it), reuse of `GanttStrip.tsx` (a small purpose-built strip
  instead), and the lesson-tour stop.

## Fused attention: the score matrix that never leaves the chip (DCI-044)

For `llm_decode`, an "Attention" control beside Prefill: three ops (S =
Q·Kᵀ/√d, softmax, P·V, the default and every earlier trace) or fused, the
FlashAttention scheme. The fused op streams K and V through on-chip blocks
with an online softmax and never writes S or P. A panel follows the current
query block (Q and the K block being folded in, the running row maximum m and
sum ℓ, the partial output Õ, and O = Õ/ℓ at the write), and an "Attention
traffic" panel compares the two kernels' memory books. `#attention` opens a
fused prefill run directly.

- `app/attention.py` (pure): `online_softmax_attention(q, k, v, b_r, b_c)`
  (re-exported from `llm.py`), `flash_blocks`, `attention_bytes`,
  `footprints`, `scale_row`. For each key block j the kernel updates
  m' = max(m, rowmax S_ij), P̃ = exp(S_ij − m'), ℓ = e^(m−m')·ℓ + rowsum P̃,
  Õ = e^(m−m')·Õ + P̃·V_j, and divides by ℓ at the end. Pinned: equal to
  softmax(QKᵀ/√d)·V within 1e-9 relative for blocks that do and do not
  divide N, and for a row whose maximum arrives in the last block.
- The books, per head, in elements times b bytes: three ops move
  b(2·nq·d + 2·nk·d + 4·nq·nk) (Q in, O out, K and V in, S out and in, P out
  and in); fused moves b(2·nq·d + 2·nk·d·T_r) with T_r = ⌈nq/B_r⌉ (K and V
  are re-read once per query block). Block sizes follow the original paper's
  rule for M bytes on chip: B_c = ⌊M/(4db)⌋, B_r = min(B_c, d). So the ratio
  tends to 2·B_r/d as N grows (pinned): it moves with on-chip memory, barely
  with N. The footprint is the other half: S takes b·N² in memory (537 MB per
  fp16 head at N = 16,384), the fused blocks b(B_r·d + 2·B_c·d + B_r·B_c) per
  SM, which always fits M (pinned).
- The spec's table, reproduced by `scale_row` and served for each die in
  `summary.attention.scale` (d = 128, fp16): N = 4,096 moves 138.4 MB with
  three ops against 182.5 MB fused at 48 KB (0.76), 88.1 MB at 100 KB (1.57)
  and 69.2 MB at 228 KB (2.00); N = 16,384 at 100 KB moves 2,164 MB against
  1,384 MB (1.56). Hand check at 48 KB: B_c = ⌊49152/1024⌋ = 48, T_r = 86,
  fused = 2·(2·4096·128)·87 = 182,452,224 bytes.
- `smem_bytes_per_sm` on the profiles, with the sources in
  `profiles.SMEM_SOURCES` (each listed in `sources.json`, test-pinned):
  NVIDIA's "Memory Information per Compute Capability" table gives 100 KB per
  SM at compute capability 8.9 and 12.x and 228 KB at 9.0, 10.0 and 10.3
  (https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/compute-capabilities.html);
  NVIDIA's list maps H100 to 9.0, B300 to 10.3, the RTX 5090 to 12.0 and the
  RTX 4060 to 8.9 (https://developer.nvidia.com/cuda-gpus; it names the
  desktop 4060, and the laptop part is the same Ada generation); AMD lists
  MI300X with 64 KiB of LDS per CU
  (https://rocm.docs.amd.com/en/latest/reference/gpu-arch-specs.html). The
  generic dies have none, so their books use a stated illustrative 100 KB and
  the panel says so.
- The toy trace: N ≤ 8, so the real block rule would always give one block.
  Instead the tile size T plays on-chip memory (spec_03's tile fits by
  construction): prefill draws query and key blocks of T rows, and at T = 1
  the toy's fused kernel moves more bytes than three ops do, the 48 KB lesson
  in miniature (pinned). Per query block i the trace has a LOAD of Q_i, then
  per key block j a LOAD of K_j and V_j (cost from bytes and bytes per cycle,
  as spec_04) and one compute state, then the write of O_i. The only writes
  are O_i, one per query block (pinned). The query block's output sits on one
  SM, chosen by block index; tensor mode lights the whole SM.
- Decode: each stream has one query row, so T_r = 1 and fusion saves only the
  S and P round trip, 4·S·b bytes per stream (pinned), small against the
  cache. Decode stays memory-bound on the KV cache. The drawing shows the N
  streams as one query block over the drawn-shared cache (spec_26's honesty
  note); the books count every stream's own cache. Fused decode multiplies
  only the true cache rows, so its macTotal is Σ 6N³ + 2·N²·S_t, the MACs
  `analyze_llm`'s decode books already counted, where the three-op drawing
  pads each cache block to N rows.
- The headline Counters keep spec_26's matmul accounting in both modes (its
  decode books already leave out S and P); `summary.attention` is the
  side-by-side ledger, attached when the run is fused or the request sets
  `attentionBooks` (the page always does for `llm_decode`). The fused op
  ignores double buffering, the smem layout and the L2 model.
- What the model leaves out: registers, the split of K across warps and every
  later FlashAttention refinement (production kernels tune B_r and B_c); L2
  hits (every block read counts as memory traffic); causal masking, which
  would halve the work; multiple heads, which multiply both kernels alike;
  and the cost of the exp and rescale work, counted as neither MACs nor bytes.
- Default traces and summaries are byte-identical (`test_default_digests.py`
  untouched). New wire fields are left off unless used: `summary.attention`,
  `llm.fusedBlocks`. Profiles gain `smemBytesPerSm`; `static.json` bodies
  carry it, plus the `#attention` preset body.
- Not built: the lesson-tour stop ("48 KB: fusion moves more bytes"); the
  `#attention` link and the books panel carry that lesson instead.

## Speculative decoding: a draft buys tokens with idle arithmetic (DCI-045)

For `llm_decode` in decode with three-op attention, a "Draft length" slider
(0 to 8, 0 = off) and a "Draft noise" slider. Each pass, a draft proposes k
tokens, the target checks all k in one k+1-row pass and keeps the accepted
prefix plus one token of its own. The trace draws k small draft states, the
verification pass (a load, then the arithmetic the load did not hide) and an
accept state named for its ticks and cross. A "Speculative decoding" panel
shows the pass under the cursor (kept, rejected and untested guesses, then
the target's token), the measured acceptance rate α beside the closed form,
cycles per token against plain decode, and the closed form's speedup at every
k. `#speculative` opens a run directly.

- `app/spec_decode.py` (pure; a seeded 64-bit LCG instead of `random`):
  `expected_tokens`, `speedup`, `best_k`, `accept_or_resample`, the toy
  language model and `simulate_speculative`. Closed form (independence
  model): E[tokens] = (1 − α^(k+1)) / (1 − α), S(k) = E / (k·c + v(k)).
  Pinned: the spec's table at c = 0.05 and v(k) = 1 + 0.02·(k + 1) (1.47,
  1.69, 1.77, 1.57 at α = 0.6; best k 3 or 4, 7, 8 for α = 0.6, 0.8, 0.9) and
  the limits: α = 0 gives one token, α = 1 gives k + 1, k = 0 is plain decode.
- Real numerics: the target is spec_26's block run on one sequence, with an
  output head over a vocabulary of N tokens and an embedding per token. The
  draft is the same network with seeded noise of scale `draftNoise` times
  each weight matrix's rms on its six block weights and its head (after the
  block's layer norm, block noise alone barely moves the draft's
  distribution). The rejection rule accepts proposal x with probability
  min(1, p(x)/q(x)) and otherwise samples from max(0, p − q) normalised, so
  the emitted tokens follow the target. Pinned: 20,000 single-position draws
  and 2,000 whole seeded passes match the target's distribution (chi-square
  below the 0.1% critical value); noise 0 accepts everything; α falls as the
  noise rises; tokens per pass sits within four standard errors of the closed
  form at the measured α over 200 passes.
- α is accepted ÷ tested: after a rejection the remaining guesses are never
  tested, so dividing by every proposal would understate it.
- Cost from the engine's own arithmetic, not a constant: a target pass over r
  positions with an S-row cache reads b(6N² + 12·r·N + 2·S·N) bytes (the six
  weight matrices, each position's activations in and out of each, the cache)
  and does r·(6N² + 2·S·N) MACs; the arithmetic overlaps the read, so the pass
  costs L + max(1, C − L) cycles. v(k) is that cost at r = k + 1 over r = 1:
  it rises slowly while the read dominates and bends up once the arithmetic
  does (pinned on H100 fp16). At the toy's N ≤ 8 the activations are a large
  share of the bytes, so v(k) climbs about 0.15 per row even while
  memory-bound; at real sizes they are a d-th of the weights.
- The draft's cost c = 0.05 plain steps per token is illustrative, as for a
  draft about a twentieth of the target's size; its MACs are counted at the
  same fraction so `macDone` counts both models and ends at `macTotal`.
- Summary: `summary.speculative` (measured α, tokens per pass and the closed
  form's, cycles per token against plain decode, speedup, best k at the
  measured α over k = 1..8, and `byK`); `llm.specPasses` per pass. The
  headline Counters figures are the speculative run's (bytes include the
  drafts at c of a step's bytes). `steps` counts passes here.
- Deviations: the spec's default `draft_noise` of 0.1 is 1.0 here, because on
  this toy 0.1 accepts about 98% of guesses; the design lives in this section
  and the module docstring rather than a `spec_32` file (as DCI-040 did).
  Speculation needs decode and three-op attention (422 otherwise).
- What the model leaves out: real acceptance is not independent per position
  and depends on context (the twin shows the measured α beside the closed
  form); a perturbed copy of the target is a kinder draft than a real smaller
  model (same architecture, same vocabulary); the draft's own cache upkeep is
  folded into c; with at most ten passes the measured α is a small sample;
  batching several sequences, tree drafts and self-drafting heads are out.

## Die temperature: leakage and throttling (DCI-001)

For the single-die matmul, a "Heat" panel: "Run this kernel long enough to
heat the die", an inlet-temperature slider and a run length (1, 5 or 15
minutes). A "Die temperature" strip draws die and heatsink temperature
against seconds with the throttle limit and the clock factor, and reads out
the peak, where the die would settle at full clock, the time below full
clock, sustained against burst throughput and the share of heat that was
leakage. `#thermal` opens a compute-bound matmul (N = 32, tile 16, double buffered) on the laptop die. Off by
default; with it on the trace is unchanged (pinned): throttling changes time
and energy, never the math.

### The model

Two lumped nodes, the die with its package (C_d) and the heatsink or cold
plate (C_s), joined by R_ds (junction to sink: package and interface) and
R_sa (sink to the inlet air or coolant at T_a):

    C_d dT_d/dt = P(T_d, f) − (T_d − T_s)/R_ds
    C_s dT_s/dt = (T_d − T_s)/R_ds − (T_s − T_a)/R_sa

The heat input reuses spec_25's constants and splits its idle floor into a
dynamic part and leakage:

    P(T, f) = idle_w·(1 − λ) + λ·idle_w·2^((T − T_ref)/25 K)
            + lane_w·L·u_c(f)·f³ + byte_w·B·u_m(f)

λ = 0.5 of the idle floor is leakage at T_ref = 40 °C, and leakage doubles
every 25 °C (the spec's 20 to 30 °C band for CMOS subthreshold leakage; an
estimate). L is the die's lane count and B its bytes per cycle. u_c and u_m
are the fractions of a kernel's time the lanes compute and the memory
streams, from the die-level books `analyze()` already keeps: load cycles L_k
(with bank replays), compute cycles C_k and the first load. At clock factor
f the compute cycles stretch to C_k/f, so a serial kernel takes L_k + C_k/f
and a double-buffered one first + max(C_k/f, L_k − first). Lane power scales
as f·V² with the voltage tracking the clock (f³, an estimate); the memory
clock is not throttled, so a memory-bound kernel barely notices the governor
(pinned).

The governor runs every 50 ms step: above t_throttle it multiplies the clock
by 0.9 (to the floor, 0.3, at most), below t_throttle − 3 K it adds 0.02, and
in the band it holds.

### The time-scale argument

The spec proposed compressing thermal time so the lesson fits a short trace.
This build compresses nothing. One kernel lasts microseconds (the twin's
cycles are illustrative, but even a 64 x 64 matmul on real silicon is a few
microseconds) and its power swings between loads and compute within it, but
the die and package respond in seconds (R_ds·C_d, 1.6 to 3 s here) and the
cooler in tens of seconds to minutes (R_sa·C_s, 6 to 72 s). Over one kernel
the die warms by about P·t/C_d: 700 W x 10 µs / 60 J/K is about 0.1 mK. So the
die sees only the kernel's average power, and the honest picture is the same
kernel back to back on the whole die, sampled once a second for real
seconds. The drawn trace stays one kernel; the strip is the long run; the
page says so.

### Integration

Backward Euler in 50 ms steps, the leakage term linearised by four Newton
iterations inside each step. Backward Euler is A-stable for the linear
network, so a long step cannot blow up: in the limit of an infinite step it
lands on the DC solution (pinned). Each step books the heat it actually
solved, so summing the two node equations gives P·dt = C_d·ΔT_d + C_s·ΔT_s +
(T_s − T_a)/R_sa·dt exactly: the run's books close to about 1e-13 (the spec
asks for 0.1%).

### Checks against independent arithmetic

- The closed-form two-node step response (eigenvalues of the 2 x 2 system)
  matches the integrator within 0.3 K at 1, 5, 30, 120 and 400 s.
- With leakage, the full-clock fixed point T = T_a + (R_ds + R_sa)·P(T) found
  by bisection matches a separate fixed-point iteration within 1e-6 K, and
  unthrottled runs settle on it within 0.05 K. Leakage's exponential gives a
  second, unstable fixed point higher up; the code takes the first crossing.
  When there is none below 200 °C (Generic-128 at a 40 °C inlet running a
  compute-bound kernel) leakage outruns the cooler: the strip says "never",
  and the governor still holds the die at its limit (pinned).
- Hand check, RTX-4060-Laptop, N = 64, T = 32, double buffered, fp32 (lanes
  busy 94% of the time, memory 47%): fixed heat 2.5 + 0.02·3072·0.94 +
  3·4·0.47 = 65.9 W; at 97.7 °C leakage is 2.5·2^(57.7/25) = 12.4 W, so
  P = 78.3 W and T = 35 + 0.8·78.3 = 97.6 °C. The page reads 97.7 °C at full
  clock. The governor holds it at 87 °C instead, below full clock 55% of the
  time, sustaining 92% of burst throughput.
- Pinned on every profile, for a compute-bound and a lighter kernel: the die
  is never above t_throttle + 3 K for more than one step (also with the inlet
  10 °C hotter); a 10 °C hotter inlet never raises sustained throughput; the
  lighter kernel never runs hotter. The laptop throttles under the long fp32
  matmul and the liquid-cooled H100 does not, both with lanes busy over 90% of
  the time.

### The constants (all estimates)

| Profile | cooling | R_ds K/W | R_sa K/W | C_d J/K | C_s J/K | inlet °C | limit °C | settles at full load |
|---|---|---|---|---|---|---|---|---|
| Generic-128 | air | 0.15 | 0.6 | 20 | 120 | 30 | 85 | about 106 (throttles) |
| Generic-512 | air | 0.05 | 0.2 | 40 | 300 | 30 | 85 | about 102 (throttles) |
| RTX-4060-Laptop | air | 0.2 | 0.6 | 15 | 100 | 35 | 87 | about 98 (throttles) |
| H100-SXM | liquid | 0.04 | 0.02 | 60 | 400 | 35 | 87 | about 75 |
| B300-Blackwell-Ultra | liquid | 0.02 | 0.012 | 80 | 500 | 30 | 87 | about 71 |
| RTX-5090 | air | 0.04 | 0.045 | 50 | 600 | 30 | 87 | about 77 |
| MI300X | air | 0.03 | 0.04 | 60 | 900 | 30 | 90 | about 81 |

The reasoning for each is in `profiles.THERMAL_SOURCES` (test-pinned to start
with "estimate:"): sink resistances sized so the part's spec_25 envelope puts
a believable temperature rise across the cooler, capacities from rough
masses of copper, aluminium, silicon and water, and limits typical of GPU
slowdown thresholds. None is a vendor figure. The H100 is given the liquid
cold plate the spec asks for; the generic teaching dies are sized to throttle
so the lesson shows on the default die.

### What the model leaves out

One lumped die node: no hotspot, no gradient across the die, no separate HBM
stacks (their heat is in the die node), and no package node between die and
sink (folded into R_ds and C_d). The governor is a simple multiplicative-
decrease, additive-increase rule on temperature only: no power cap, no
current limit, no per-SM clocks, and it acts every 50 ms where real ones act
faster. Voltage is assumed to track frequency linearly (f³). Leakage depends
on temperature only, not on voltage. The fan or pump runs at a fixed speed,
so R_sa is constant. The inlet temperature is fixed (no room or loop
heating). Two dies (spec_27) and chained workloads (mlp_step, llm_decode)
are refused (422) rather than modelled; tensor mode is allowed and simply
changes the duty cycle through the books.

Deviations from the spec: no per-state `t_die`, `leak_w` or `clock_factor`
fields (each would be constant to a millikelvin across one kernel; they ride
on the per-second samples instead); no time compression (argued above); a
`thermal` toggle with `thermalSeconds` and `ambientC` instead of a `repeat`
knob; the die tint is not built, the strip carries the temperature.

## Voltage droop: the edge where the lanes wake (DCI-118)

The power model (spec_25) has edges where the watts jump, the biggest when
the lanes go from waiting on a load to all doing math. A real chip cannot
draw those amps instantly: the current comes through package and board
inductance, so the die's voltage sags first (the die capacitance against the
package inductance, around 100 MHz), again as the package capacitors run
down (a few MHz), and a third time while the regulator catches up. The droop
strip under the Counters panel (deep link `#droop`; any profile with a
ladder) asks what happens if every lane woke at once, and prices the three
answers: a guardband on the rail, a wake ramp, and a clock stretcher.

On the H100-class ladder (686 A full-die edge, 0.80 V rail, ±5 % band, 40 µΩ
load line): the step sags 343 mV beyond the load line, which would take a
330 mV guardband (41 % of the rail, +99.6 % dynamic power); waking the lanes
over 184 ns keeps it inside the 12.5 mV budget and costs 0.009 % of
throughput at a thousand such edges a second. The one-line reason: a ramp's
overshoot through an inductance L is at most 2·L·ΔI/t_r, whatever the
capacitance. A stretcher that halves the clock on a droop cuts the step's
sag to 157 mV, but released at once it never settles on this ladder (each
restore is a new half-size edge, and the die capacitor's ESR alone drops the
voltage past the trip); with hysteresis and a release ramped over 109 ns it
settles in 140 ns.

- **Illustrative.** Every ladder constant and every rail voltage is
  illustrative (`profiles.PDN_SOURCES`); no vendor publishes a GPU's core
  voltage or PDN. The four ladders besides H100's are its ladder resized to
  each die's full-die current at the same target-impedance ratio, so the
  lesson is the same on every die. The comparisons (step against ramp, ramp
  against guardband, the stretcher's release) are the twin's reasoning.
- **Sources read.** Das, "Power Delivery Networks 101", Arm Research, 2018
  (the three resonances and their bands):
  https://developer.arm.com/community/arm-research/b/articles/posts/power-delivery-networks-101 ;
  Shi and Li, "A Wakeup Rush Current and Charge-up Time Analysis Method for
  Programmable Power-Gating Designs", Synopsys, SOCC 2007 (gradual turn-on
  as the rush-current fix):
  https://www.synopsys.com/apps/docs/pdfs/sps/programmable_wakeup_soc07.pdf
- **Wire.** `POST /api/pdn` `{profile, rampNs}` (the full-die what-if, with
  the table and both stretchers), `GET /api/pdn/ladders`, and
  `Workload.pdn` (+ `pdnRampNs`, `pdnStretch`) for `Summary.pdn`: every power
  edge of the trace priced from rest. Off by default; the trace never
  changes, and every earlier answer keeps its bytes.
- Derivations, the integrator and the deviations: `spec_32_voltage_droop.md`.
  `scripts/gpu_pdn_tables.py` re-computes the table by a different method.

## What a clock costs in years: silicon wear-out (DCI-133)

The thermal run (DCI-001) says what a clock does to the die's temperature;
the wear ledger says what that costs in life. Three mechanisms, each an
acceleration factor against a reference state (full clock, the compute-bound
kernel's steady temperature): electromigration (Black's equation, current
density going with the clock squared), gate-oxide breakdown (a power law in
voltage) and NBTI (a threshold shift growing as t^(1/6), which by the
spec's Lemma 1 enters Miner's rule with its exponents multiplied by six).
Tick "Price this run in years of silicon life" on the thermal strip (deep
link `#wear`): one line gives the life at the run's rate and each
mechanism's share, two more the life at clock 0.8, 0.9 and 1.0 and at the
inlet 10 K colder and hotter, and a faint dashed line on the strip is the
wear rate on a log axis.

On H100-SXM's thermal constants: a 10 % boost on a compute-bound kernel at
35 °C cuts the modelled life from 5.0 to 0.16 years (the oxide's voltage
term alone multiplies damage 94-fold); a 10 % cut stretches it to 41.7.
Coolant matters as much as clock: 11.3 years at 25 °C, 2.2 at 45 °C. A
memory-bound kernel gains nothing above its knee, so the planner
(`POST /api/wear/plan`, equal marginal wear per unit of throughput) clocks
those to the knee and spends the saved life boosting compute kernels when
the coolant is cold: +0.58 % throughput at the same five years, or 6.70
years instead of 5.0 at the same throughput.

- **Relative, not predictive.** Every wear constant is an estimate, inside a
  cited range where one was read; the UI labels each "(estimate)". The
  boosted row puts the die above the 87 °C limit, a state the governor
  prevents; real parts ship with guardbands sized for their boost tables.
  NBTI recovery and electromigration's short-wire immunity are ignored, both
  on the cautious side. V = f is the twin's crude assumption.
- **Sources read.** Black's equation and n = 2:
  https://en.wikipedia.org/wiki/Electromigration ; copper n 1–2, Ea
  0.8–1.2 eV, the power-law TDDB model, BTI time exponent 0.17 (Babu et
  al., "Extending Silicon Lifetime", 2025): https://arxiv.org/html/2503.21165v1 ;
  the NBTI power law and its partial recovery:
  https://en.wikipedia.org/wiki/Negative-bias_temperature_instability .
  The TDDB exponent (40), the NBTI voltage exponent and activation energy,
  the weights and the 5-year design life are estimates; JEDEC JEP122 was not
  read.
- Lemmas, the theorem, the tables and the deviations (among them: convexity
  fails at the memory-bound knee, which the planner does not need):
  `spec_33_silicon_wear.md`. `scripts/gpu_wear_tables.py` re-computes the
  tables by different numerics.

## Mixture of experts: capacity, router skew and placement (DCI-208)

`POST /api/moe` (`app/moe.py`, panel at `#moe`, proofs in
[`spec_moe.md`](spec_moe.md)) runs one mixture-of-experts layer on two dies and
returns a 64-expert, top-8, 8-GPU table beside it. It needs a die with a link.

What the tests pin:

- With a fair router a capacity factor of 1.0 drops 0.58 % and 1.25 drops
  none. With the hottest expert at 4.38 times its fair share, 1.0 drops 20.8 %
  and staying under 1 % needs 3.74.
- Dropless, at that skew, the busiest GPU is 2.40 times the mean in index
  order, 1.31 round-robin and 1.037 longest-first. The 1.037 lets a GPU hold 9
  experts instead of 8; held to 8 each the greedy rule gives 1.113.
- The drawn case: every routed token is computed or counted as dropped.

The router skew is a teaching knob, the hidden width in the all-to-all figure
is illustrative, and each expert is one matmul. `python3
tools/gpu_moe_tables.py` recomputes the tables without the app (about two
minutes).

## Operands on the host: the second roof (TI-001)

Every other trace starts with A and B already in device memory. "Where A and B
start" (matmul, one die) puts them on the host: the trace gains an `upload` step
before the first load and a `download` step after writeback, the header reads
Link-bound, and the roofline gets a second, dotted sloped roof with a second dot
for the whole offload. A slider shares one copy of B across 1 to 1000
multiplies. The trace is always the first multiply, which carries B; the
per-multiply figures share it. Deep link: `#host-link`.

Link rate in the sim = device bytes per cycle x (link GB/s / memory GB/s).

| Die | Link | Ratio | Basis |
|---|---|---|---|
| H100-SXM | PCIe 5.0 x16 to an x86 host | 63 / 3350 | NVIDIA product page (3.35 TB/s, PCIe Gen5) and Hopper blog (64 GB/s each way); 63 GB/s is the line rate, measured copies are lower |
| RTX-4060-Laptop | PCIe 4.0 x8 | 15.75 / 256 | 256 GB/s from NotebookCheck; **x8 is an estimate**, public listings disagree |

Other dies have no entry and answer 422.

For square N and r multiplies sharing B, the link moves (2 + 1/r) N^2 elements
while the die does N^3 multiply-accumulates, so they take equally long at
N = (2 + 1/r) x bytes per element x MACs per cycle / link bytes per cycle.
H100, FP32, r = 1: N = 638 in the sim's teaching units, and about 6,381 from
the datasheet rates (33.5 TMAC/s, 63 GB/s). At N = 64 the link takes about ten
times as long as the arithmetic. The page's slider stops at N = 8.

Not modelled: launch latency (it matters for matrices this small), Grace hosts
on NVLink-C2C, and copies overlapping compute. Move data once, use it many times.

## The slice a step consumes, and the C grid's contract (DCI-386, DCI-390)

On a compute step the matrix panels bracket the columns of A and the rows of B
the step multiplies, `[k − r, k)` inside the active tiles, and tag them
(`column k 5`, `rows k 33–48`, counted from 1 so the last number is the `k`
the counters show). The C panel's label reads `+= rank-r`. A scalar step is
one outer product; a tensor step is `ranksPerStep` of them at once. The helper
is `frontend/src/rankSlice.ts`, and its MAC count for a step equals the
engine's `macDone` increment on every compute state of every fixture trace.

The C grid replays the trace to find each cell's depth
(`frontend/src/cellDepths.ts`). The sum of those depths equals `macDone` at
every cursor. That is checked on fifteen real engine traces (serial,
double-buffered, tensor, rectangular, ragged, column-major tile order, host
operands) kept in `frontend/tests/fixtures/traces.json`:

```
cd GPU/backend  && .venv/bin/python scripts/dump_fixture_traces.py   # refresh after an engine change
cd GPU/frontend && npm test                                          # node --test tests/*.test.mjs
```

`backend/tests/test_fixture_traces.py` fails while the fixture is stale. The
replay caps a depth at K, so a state that over-counts past K is not caught by
the sum alone; the fixture freshness test is what covers that case.

## Inside the MMA step: a grid of multiply-add cells (DCI-360)

On a tensor run (`#systolic` opens one: H100, N = 16, fp16) a panel under the
die opens the MMA step that spec_23 paints as one colour. It is a generic
output-stationary systolic array, R × C cells for the C tile the step works
on (at most `mmaM` × `mmaN`). Row i of A enters from the left i beats late,
column j of B enters from the top j beats late, every value moves one cell a
beat, and cell (i, j) multiplies rank k on beat k + i + j. A K-deep product
therefore takes K + R + C − 2 beats and each cell is busy for K of them.

| Case | Grid | Ranks before the grid empties | Beats | Grid busy |
|---|---|---|---|---|
| N = 8, no tiling | 8 × 8 | 8 | 22 | 36.4% |
| N = 16, no tiling | 16 × 16 | 16 | 46 | 34.8% |
| N = 64, tile 16, serial | 16 × 16 | 16, at every step | 46 | 34.8% |
| N = 64, tile 16, double-buffered | 16 × 16 | 64 (four steps) | 94 | 68.1% |
| N = 64, tile 8, double-buffered | 8 × 8 | 64 (eight steps of 8) | 78 | 82.1% |
| N = 32, no tiling | 16 × 16, one of four | 32 (two steps) | 62 | 51.6% |
| N = 64, tile 32, serial | 16 × 16, one of four | 32 (two steps per load) | 62 | 51.6% |

All of it is illustrative. NVIDIA does not document its tensor cores as
systolic arrays; the panel's info note says so, and names matrix engines such
as Google's TPU as the kind of hardware that is drawn this way (a statement
from the catalog spec, not re-read from a source for this build).

- `frontend/src/systolic.ts` is pure and computes every figure above from the
  trace; none is typed into the panel. `tests/systolic.test.mjs` checks it
  against a second model that shares no code with it: a grid of registers that
  shifts A right and B down each beat, multiplies what meets, and must
  reproduce A·B, the beat count, the busy cell-beats and the rank every cell
  works on at every beat.
- A run of MMA steps on one output tile with no other state between them
  streams: the grid keeps its sums and the beat counter runs across the run.
  Double-buffered traces stream through a whole tile. Serial traces stream
  too when a k-tile is deeper than `mmaK` (tile 32 holds two 16-rank chunks
  per load), which the catalog spec did not expect.
- A tile larger than `mmaM` × `mmaN` takes several grids; the first is drawn
  and the caption says how many there are.
- Beats are sub-ticks of one trace state. While the run plays, the panel reads
  the wall clock between two ticks of the playback clock in `App.tsx`; paused,
  a slider steps beats. The cursor, the trace and the engine are untouched,
  and under reduced motion the panel does not animate.
- Between MMA steps the panel stays up and shows the last one finished (or the
  first one empty), so the page does not jump at every load. Scalar runs never
  show it. Two-die runs and fused attention ops do not show it either, as the
  matrix panels do not.
- Not built: a guided-lesson tour step. The GPU tour (spec_18) replays CUDA
  recordings on the Live tab and has no simulator state to stand on.

## What the dtype does to the answer: accumulator precision and summation order (DCI-388)

The C panel showed exact sums in every dtype. `#numerics` turns on a replay
(`POST /api/numerics`, `backend/app/numerics.py`) that rounds every addition
the trace makes, in the trace's own order, in a chosen accumulator format
(fp32, fp16 or bf16; the workload's dtype is the input format). C then shows
what that accumulator holds, a cell off the exact sum carries a corner mark,
and the Numerics panel gives the counts, the largest error, a worst-case
bound and the running sum of the worst cell. `/api/simulate` is untouched:
the replay is a separate route that reads the trace and never changes it.

What it shows, all computed and pinned in `backend/tests/test_numerics.py`:

- On the twin's operands (whole numbers 1 to 9) a bf16 accumulator is wrong
  in 210 of 256 cells at N = 16, 919 of 1,024 at N = 32 and 4,047 of 4,096 at
  N = 64 (worst 0.80%, 1.29%, 2.74%). An fp16 accumulator is exact up to
  N = 64, because the largest cell is 1,866 and fp16 holds every whole
  number up to 2,048.
- Tile size, double buffering, tile order and the L2 never change C: each
  cell's ranks arrive in order whatever the schedule, so the fingerprint in
  the panel does not move.
- "Sum each step's ranks first" (a modelling switch, not a claim about any
  GPU) does change it on the tensor path: at N = 64 the worst error falls
  from 2.74% to 0.58%. With that switch on, a tile under 16 ranks shortens
  the steps and C changes with the tile size.
- `GET /api/numerics/study` carries seeded sums up to K = 4,096: a running
  fp16 sum of positive terms ends 7.0% low, the same sum in sqrt(K) blocks
  0.075%, and bf16 75% low. These are estimates on the study's own data.

Sourced: nothing. The format parameters and the bound are from memory and
are checked against the C library's conversions and against exact rational
arithmetic. Estimated or illustrative: the study (seed 388, 12 trials) and
the mean-step stagnation model. Not modelled: int8, fp8 and fp4 (refused),
`mlp_step` and `llm_decode`, fused multiply-add, and any real accumulator's
width. The derivation, the deviations from the catalog spec and the open
decisions are in `spec_34_accumulator_numerics.md`; the second implementation
is `tools/accumulator_tables.py`.

The C grid looks its rounded values up in the backend's partial sums at the
depth `cellDepths` gives. `frontend/tests/numerics.test.mjs` checks that
lookup against the replay's own counts on `frontend/tests/fixtures/numerics.json`
(`backend/scripts/dump_numerics_fixture.py`, kept fresh by the backend test).
