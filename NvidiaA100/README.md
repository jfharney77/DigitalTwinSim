# NVIDIA A100: thirteen bits for eight times

Ampere's data-center GPU (2020), and the one idea it introduced that every
FP32 program meets without asking: **TF32**. An FP32 matrix multiply can run
on the 6,912 FP32 cores, keeping all 24 significant bits of every input, at
19.5 TFLOPS peak; or on the 432 Tensor Cores in TF32, which rounds every
input to 11 significant bits, multiplies exactly, adds in FP32 and hands back
FP32, at 156 TFLOPS. The program's code is the same either way; a library
setting picks, and PyTorch turned it off for matmuls in 1.12.

```bash
scripts/dev.sh NvidiaA100        # backend :8177, frontend :5350
```

## The trace: `GET /api/matmul`

One 8,192 x 8,192 FP32 GEMM; the twin's exact check uses a 4 x 4 block of
outputs with k = 1,024 products each and inputs of mixed sign.

| Phase | Path | What it shows |
|---|---|---|
| `fp32-code` | FP32 | the program asks for FP32 and names nothing else |
| `cuda-cores` | FP32 | 19.5 TFLOPS, 56.4 ms at peak, error 1.1 x 10^-6 |
| `round-inputs` | TF32 | every input rounded from 24 to 11 significant bits |
| `exact-products` | TF32 | 11 x 11 bits fits in 24: all 16,384 products exact in FP32 |
| `fp32-sums` | TF32 | FP32 accumulation, IEEE FP32 out |
| `eight-times` | TF32 | 156 TFLOPS, 7.0 ms at peak, error 1.5 x 10^-4, x 139 (signature beat `thirteen-bits-for-eight-times`) |
| `who-decides` | TF32 | the library default: PyTorch's matmul flag True in 1.7 to 1.11, False from 1.12; cuDNN's True |

`POST /api/run` runs any k (64, 256, 1,024, 4,096), signs (mixed or
positive) and n (1,024 to 16,384) both ways. `#mm=<k>/<signs>/<n>` links
one, for example `#mm=64/mixed/4096`. A value off the options is a 404.

## How the arithmetic works (`backend/app/engine.py`)

Every input is an integer times 2^-20, so it is exactly an FP32 number, and
every product and partial sum is an integer times 2^-40. Python integers
hold them exactly; rounding to p significant bits (to nearest, ties to even)
is integer arithmetic. The exact answer is the integer sum. The FP32 path is
one rounding per fused multiply-add; the TF32 path rounds each input to 11
bits and then does the same. The error is normwise: max |C - exact| / max
|exact|.

What the twin does not model: how a Tensor Core groups additions inside one
MMA step (not published), so both paths add in order and differ only by the
input rounding; anything but peak arithmetic in the times (memory, launch,
clocks; PyTorch measured "~7x", not 8); subnormals and overflow (the inputs
are far from both).

## Invariants (pinned in `backend/tests/`)

- `round_sig(n, 24)` equals the C library's float32 rounding (struct `f`)
  on test integers, ties included; every input is exactly an FP32 number.
- On every k and sign: every TF32 product is exact in FP32, the TF32 error
  is above the FP32 error, and no input moves by more than 2^-11.
- The time ratio is exactly 8 at every n, and the FP32 time is 2n^3 at
  19.5 TFLOPS.
- 108 SMs x 64 cores x 2 x 1.41 GHz is 19.5 TFLOPS within 0.05; TF32 is 1 +
  8 + 10 = 19 bits; 156 / 19.5 = 8; FP16 is twice TF32.
- The use cases quote x ~140, x ~1,800 and x ~5, and the tests hold them to
  the engine.
- The signature beat points at `eight-times`; the tour's one question comes
  on the beat before it and its answer is 8x.
- Engine and tour are pure (AST-checked); the trace is deterministic.

## Sourced, the twin's arithmetic, not read

**NVIDIA, "NVIDIA Ampere Architecture In-Depth" (14 May 2020)**, read as a
summary with quotes on 2026-12-22: "TF32 includes an 8-bit exponent (same as
FP32), 10-bit mantissa (same precision as FP16), and 1 sign-bit"; TF32
Tensor Cores "read FP32 data and use the same range as FP32 with reduced
internal precision, before producing a standard IEEE FP32 output"; "By
default, TF32 Tensor Cores are used, with no adjustment to user scripts";
Table 1's peaks (FP64 9.7, FP64 Tensor Core 19.5, FP32 19.5, TF32 156 and
312 sparse, FP16/BF16 312, INT8 624); 108 SMs, 64 FP32 cores and 4 Tensor
Cores per SM, 1410 MHz boost, TSMC 7nm N7, 54.2 billion transistors, 826
mm2, 40 MB L2, 40 GB of HBM2 at 1555 GB/s; "up to 8x more throughput
compared to FP32 on A100".

**NVIDIA's A100 product page**: the same peaks; 80 GB HBM2e at 2,039 GB/s
(SXM) and 1,935 GB/s (PCIe); 400 W SXM; NVLink 600 GB/s; PCIe Gen4 64 GB/s;
"up to 20X higher performance over the NVIDIA Volta with zero code changes".

**PyTorch's CUDA semantics notes (docs 2.16)**: TF32 means "rounding input
data to have 10 bits of mantissa, and accumulating results with FP32
precision"; the matmul flag "defaults to True in PyTorch 1.7 to PyTorch
1.11, and False in PyTorch 1.12 and later"; the cuDNN flag "defaults to
True"; a 10240 x 10240 matmul ran "~7x faster" with a relative error
"approximately 2 orders of magnitude larger"; `fp32_precision` ('ieee' or
'tf32') from 2.9, with `allow_tf32` to be deprecated.

**The twin's arithmetic.** 6,912 and 432 (108 x 64, 108 x 4); 24 and 11
significant bits (the hidden 1) and the 13 dropped; the peak-check 19.49
TFLOPS; every time (2n^3 at peak); every error, ratio and example bit
pattern (exact runs on the twin's own deterministic matrices, not on any
real model). The map is a logical drawing, not the die.

**Not read, or left out.** NVIDIA's TF32 blog post (the URL tried gave an
archive page) and the A100 datasheet PDF (not readable as text); whether
the hardware rounds or truncates (PyTorch says rounding; the twin rounds to
nearest even); the 40 GB part's full product table; GA100's GPC and HBM
stack layout; the year PyTorch 1.12 shipped.
