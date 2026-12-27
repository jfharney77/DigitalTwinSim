# TI-041 NvidiaJetsonOrinNanoSuper: a small language model's token rate follows the memory clock, so the GPU clock is the wrong ruler
- **Category:** Intelligence
- **Priority:** P1
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The 25 W token rate is interpolated on the GPU clock cap. Generating one token reads the whole
model from memory, so decode is normally bandwidth-bound, and the 25 W and MAXN SUPER rows have the
same memory clock. Draw the bandwidth ceiling and show that the two rulers disagree.

## Current state
- `NvidiaJetsonOrinNanoSuper/backend/app/engine.py`, `token_rate()`: straight line on
  `gpu_max_mhz` from 27.7 tokens/s (612 MHz) to 43.1 (1,020 MHz). At 25 W (918 MHz) it gives 39.3.
- The same file's table: memory 2,133 MHz at 15 W, 3,199 MHz at both 25 W and MAXN SUPER.
- `anatomy.py` quotes NVIDIA's 68 and 102 GB/s; `WEIGHTS_GB = 2.0`. Nothing multiplies them.

## Proposed design
`ceiling = bandwidth / bytes read per token`. With the twin's 2.0 GB: 34 tokens/s at 68 GB/s,
51 at 102 GB/s. NVIDIA's measured 27.7 and 43.1 are 81% and 84% of those ceilings, and their ratio
(1.56) sits close to the memory clock ratio (1.50). A memory-ruled estimate puts 25 W near 43, not
39.3.

Phase 1: add `ceilingTokS` to the mode table response (not to the trace) and a two-roof chart: the
memory ceiling and the GPU-clock line per row, with NVIDIA's two measured points marked. State
that 25 W has no published figure and the two methods give 39 and about 43.
Phase 2, only if a source or a measurement at 25 W is found: replace the interpolation and
re-accept the golden digest.

## Implementation steps
1. Add `token_ceiling(mode, weights_gb)` beside `token_rate`.
2. Extend `/api/powermode`'s table rows and add `RateRoof.tsx`.
3. Level the caption at 1, 3, 5.
4. Search NVIDIA's posts and forums for a 25 W Llama 3.2 3B figure; record what was read.
5. Correct the `token_rate` docstring to name the competing model.

## Acceptance criteria
- Ceiling depends on memory clock and weight size only; changing GPU clock leaves it unchanged.
- Both measured points lie below their ceilings.
- 25 W and MAXN SUPER have equal ceilings.
- Phase 1 leaves the trace states byte-identical.
- A 4 GB model halves every ceiling.

## Sources to confirm
- The 68 and 102 GB/s figures are NVIDIA's claims already cited by the twin.
- That all 2.0 GB are read per token is an approximation (embeddings are not; the KV cache adds).
  The twin's comment says weights are about 1.6 GB, which would raise the ceilings; show both.
- Efficiency of 81 to 84% is derived from NVIDIA's figures, not published.

## Risks
- The 15 W endpoint is the original configuration's figure borrowed for the Super 15 W row, so the
  ratio comparison carries that approximation.
- Phase 2 would change the "1.4 times the rate" label and the Learn course.
