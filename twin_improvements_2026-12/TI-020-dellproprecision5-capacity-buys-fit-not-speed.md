# TI-020 DellProPrecision5: the 64 GB module lets a 40 GB model fit in memory but leaves the memory bus at 136.5 GB/s, so capacity buys fit and not speed
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin's upgrade goes from 16 to 64 GB and ends "the same work, now in memory". A buyer running local AI will next ask whether it is now fast. LPCAMM2 is one 128-bit module at 8533 MT/s before and after, so the peak is 8533 x 128 / 8 = 136.5 GB/s either way. A model whose weights are all read for each token cannot exceed bandwidth divided by weight size: 3.4 tokens/s for 40 GB, 17 tokens/s for 8 GB. The upgrade moves a model from "cannot load without paging" to "loads and runs at 3.4".

## Current state
- `DellProPrecision5/backend/app/engine.py` carries `installed_memory_gb`, `usable_memory_gb`, `memory_speed_mtps` (8533 both sides) and `paged_to_disk_gb` against `WORKING_SET_GB = 40`.
- No bandwidth in GB/s appears anywhere in the state; no consumer of the memory is modelled.
- DCI-176 draws installed, usable and paged bars. It is about capacity, not rate.

## Proposed design
- New pure module `backend/app/fit.py`: `peak_gbps(mtps, width_bits)`, `token_ceiling(model_gb, gbps)` and `verdict(model_gb, memory_gb, gpu_gb)` returning `gpu` (fits in the card's 6 or 8 GB), `system` (fits in system memory only) or `pages`.
- Model sizes are plain sizes in GB (4, 8, 20, 40, 60), not named models.
- When paged, the ceiling uses a labelled estimate for SSD read rate (for the part that does not fit) and a harmonic combination; show it as an estimate.
- API: `GET /api/fit?memory_gb=16|32|64&model_gb=`. Trace unchanged.
- UI: a small table under the trace with rows by model size and columns 16/32/64 GB; each cell says where it runs and its ceiling. The row for the twin's own 40 GB is marked.

## Implementation steps
1. Confirm the module's 128-bit width from a JEDEC or Dell statement ("dual-channel" is already sourced).
2. Decide how much of installed memory the OS keeps (estimate, stated).
3. Write `fit.py`, tests, endpoint, leveled prose, panel, smoke route.

## Acceptance criteria
- `peak_gbps(8533, 128)` rounds to 136.5 and is the same for 16, 32 and 64 GB.
- For any model that fits at both sizes, the ceiling is identical at 32 and 64 GB.
- 40 GB pages at 16 and 32 GB and does not at 64 GB.
- The soldered 9600 MT/s peer gives 153.6 GB/s, 12.5 percent more, computed by the same function.
- `GET /api/upgrade` stays byte-identical.

## Sources to confirm
- 8533 MT/s and one dual-channel module: Dell's PW516261 document, already cited. 128 bits: to confirm.
- SSD read rate and OS reservation are estimates.
- The "all weights read once per token" ceiling is the standard upper bound for autoregressive decoding with batch 1; real rates are lower and depend on software. Say "ceiling" everywhere.

## Risks
- Readers may take the ceiling as a benchmark. Label it as arithmetic.
- Discrete GPU memory has its own far higher bandwidth; do not imply the 136.5 applies to it.
