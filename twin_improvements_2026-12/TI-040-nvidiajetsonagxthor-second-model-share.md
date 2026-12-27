# TI-040 NvidiaJetsonAGXThor: a second model fits in 128 GB but not in 3.1 ms of slack
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin offers "a second model beside the policy" as a memory option. Memory is not the limit.
The GPU time is. Show how much of the GPU a second model may take before the loop misses.

## Current state
- `NvidiaJetsonAGXThor/backend/app/engine.py`: 46,900 us of work in a 50,000 us period, of which
  39,900 us is the policy call. Slack is 3,100 us.
- `catalog.py` has a "A second model beside the policy" option and warns it takes GPU time; MIG is
  listed. No number follows from either.
- `chunking.py` (DCI-203) handles latency spread and calling the policy every h ticks, with one
  model on the GPU.

## Proposed design
Pure module `sharing.py`, three schedules for a second workload:
1. `time-slice` with GPU share s: policy time = 39.9 ms / (1 - s). Largest s that fits is
   3.1 / 43.0 = 7.2% (assumes the whole call is GPU-bound).
2. `run-to-completion` kernels of length b ahead of the tick: worst case adds b, so any b over
   3.1 ms can miss.
3. `chunked` (h >= 2): the second model gets the ticks without a policy call. At h = 2 one
   39.9 ms call falls in every 100 ms, leaving about 60 ms of GPU time with no policy work.
MIG is shown as a fourth row marked "cannot be computed": no published policy time on a slice.

API: `GET /api/sharing?share=&kernelMs=&horizon=`. UI: a two-tick timeline under `#chunking`,
policy and second model in two colours, deadline line, misses in red. Default trace unchanged.

## Implementation steps
1. Write `sharing.py` in integer microseconds, reusing the stage constants.
2. Add the endpoint, panel and leveled captions.
3. Write an independent check in `tools/`, as `thor_chunk_tables.py` does for chunking.
4. Link the catalog option to the panel.

## Acceptance criteria
- s = 0 reproduces 46,900 us of work and zero misses.
- The break-even share is 72 permille; 1 permille above it misses.
- A kernel of 3,100 us does not miss and 3,101 us does.
- Admissible second-model time per 100 ms is larger at h = 2 than at h = 1.
- The default `/api/loop` answer is byte-identical.

## Sources to confirm
- What JetPack 7 offers for GPU scheduling between processes (compute preemption, MPS, MIG on
  T5000): read NVIDIA's documentation and cite only what it states.
- That the whole 39.9 ms is GPU-bound is an assumption; say it beside every figure.
- Second-model kernel lengths are estimates entered by the reader.

## Risks
- Real schedulers do not divide time as cleanly as a share; this is a lower bound on harm.
- A reader could take 7.2% as a product limit. It belongs to this build, in MAXN, at 20 Hz.
