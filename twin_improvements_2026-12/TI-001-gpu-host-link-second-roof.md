# TI-001 GPU: a matmul whose operands start on the host is bound by the PCIe link long after it stops being bound by HBM

- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
Every GPU trace starts with A and B already in device memory. A real offload sends them over the host link first and brings C back. For N x N FP32 the link moves 12N^2 bytes for N^3 multiply-accumulates, an intensity of N/12, and the link is about 50 times slower than HBM on an H100-class card. So the matrix size at which the GPU becomes compute-bound is about 50 times larger when the data starts on the host. Add that second roof and a "cold or resident" switch.

## Current state
- `GPU/backend/app/engine.py` (`analyze`, `_die_serial_cycles`) charges tile loads against `bandwidth.bytes_per_cycle`, the device memory. There is no host copy before the first load or after writeback.
- `GPU/backend/app/profiles.py` gives each die `bytes_per_cycle` and `macs_per_cycle` (H100-SXM 16 and 16) and an NVLink `link` for two GPUs. No host link.
- `GPU/backend/app/anatomy.py` draws a PCIe block on each die. No trace ever uses it.
- I found no spec for this in `GPU/spec_*.md`, `duet_claw_improvements/` or `future_enhancements/`.

## Proposed design
- Profile: `host_link: HostLink | None` with `ratio_to_memory` (link GB/s over memory GB/s) and a label. H100-SXM: about 63 / 3350. RTX 4060 Laptop: estimate from its lane count and GDDR6 bus.
- Request: `operands: "resident" | "host"`, default `resident`.
- Engine: a pure `host_transfer(profile, workload)` returning up bytes (A, B), down bytes (C), cycles at `bytes_per_cycle * ratio`, and the crossover N. With `host`, the trace gets an `upload` step before the first load and a `download` step after writeback; no lanes light and the IO block does.
- Also `reuse_count` (1 to 1000): upload B once and multiply it repeatedly. The link cost per multiply falls toward A up and C down.
- Summary and `RooflineChart.tsx`: a second sloped roof for the link and a second dot for the whole-offload intensity.
- Worked example to pin, H100-SXM at N = 64 in the sim's units: compute 262,144 / 16 = 16,384 cycles; 49,152 bytes at about 0.30 bytes per cycle is about 163,000 cycles, ten times the arithmetic.
- The default request stays byte-identical.

## Implementation steps
1. Add `HostLink` to `models.py` and values to `profiles.py`, each with its source or "estimate".
2. Write `app/hostlink.py` (pure) with the cycle and crossover closed forms.
3. Wire the two extra steps into `simulate` behind the flag.
4. Frontend: the switch, the reuse slider, the second roof, the lit IO block.
5. Tests, then a lesson line: "move data once, use it many times".

## Acceptance criteria
- `operands=resident` leaves golden digests unchanged.
- Upload bytes equal (M*K + K*N) * dtype bytes; download equals M*N * dtype bytes.
- At N = 64 on H100-SXM the link cycles are between 9 and 11 times the compute cycles.
- The crossover N scales inversely with `ratio_to_memory` and rises when tensor mode raises MACs per cycle.
- With reuse 1000 the per-multiply link cost is within 1% of (A up plus C down).
- A profile with no `host_link` returns 422 for `operands=host`.

## Sources to confirm
- H100 SXM memory bandwidth and FP32 throughput (NVIDIA datasheet) and usable PCIe 5.0 x16 bandwidth. 63 GB/s is the one-direction line rate and measured copies are lower.
- In real units the crossover is near N = 6,400 (estimate from 33.5 TMAC/s over 63 GB/s); the sim's teaching units put it near N = 640. Show both and say which is which.

## Risks
- The sim's N stops at 64, so every offload there looks link-bound. That is true for tiny matmuls, but launch latency also matters and is not modelled. Say so.
- SXM systems with NVLink to the host CPU have a different link; make the label name the case.
