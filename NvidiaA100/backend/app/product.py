"""The NVIDIA A100's figures, each with where it was read.

Read on 2026-12-22, as summaries with verbatim quotes:

* NVIDIA's "NVIDIA Ampere Architecture In-Depth" developer blog (14 May
  2020): the TF32 layout, how TF32 Tensor Cores compute, "no adjustment to
  user scripts", Table 1's peak rates, the SM count, cores per SM, boost
  clock, process, transistors, die size, L2, 40 GB of HBM2 at 1555 GB/s.
* NVIDIA's A100 product page: the same peak rates, the 80 GB HBM2e and its
  bandwidth, 400 W SXM, "zero code changes".
* PyTorch's CUDA semantics notes (docs 2.16): TF32 rounds inputs to 10
  mantissa bits and accumulates in FP32; the matmul flag defaulted to True
  from 1.7 to 1.11 and to False from 1.12; the cuDNN flag defaults to True;
  "~7x faster" and "approximately 2 orders of magnitude larger" relative
  error on a 10240 x 10240 matmul.

Where a figure is the twin's arithmetic on the above, its basis says so.
Pure: no imports beyond typing.
"""

from __future__ import annotations

AMPERE_URL = "https://developer.nvidia.com/blog/nvidia-ampere-architecture-in-depth/"
A100_URL = "https://www.nvidia.com/en-us/data-center/a100/"
PYTORCH_URL = "https://docs.pytorch.org/docs/2.16/notes/cuda.html"

AMPERE = "NVIDIA Ampere Architecture In-Depth, 2020-05-14"
PRODUCT = "NVIDIA A100 product page"
PYTORCH = "PyTorch CUDA semantics notes, 2.16"
ARITH = "the twin's arithmetic"

# --- The formats: Ampere In-Depth ---------------------------------------------
#: "TF32 includes an 8-bit exponent (same as FP32), 10-bit mantissa (same
#: precision as FP16), and 1 sign-bit."
FP32_EXPONENT_BITS = 8
FP32_MANTISSA_BITS = 23          # IEEE 754 binary32 (the standard, not NVIDIA's page)
TF32_EXPONENT_BITS = 8
TF32_MANTISSA_BITS = 10
FP16_EXPONENT_BITS = 5           # IEEE 754 binary16
FP16_MANTISSA_BITS = 10
#: Significant bits counting the hidden leading 1.
FP32_SIGNIFICAND = FP32_MANTISSA_BITS + 1      # 24
TF32_SIGNIFICAND = TF32_MANTISSA_BITS + 1      # 11
BITS_DROPPED = FP32_SIGNIFICAND - TF32_SIGNIFICAND   # 13

# --- Peak rates, dense, SXM: Ampere In-Depth Table 1 and the product page --------
FP64_TFLOPS = 9.7
FP64_TC_TFLOPS = 19.5
FP32_TFLOPS = 19.5
TF32_TFLOPS = 156.0
TF32_SPARSE_TFLOPS = 312.0
FP16_TFLOPS = 312.0
INT8_TOPS = 624.0

# --- The chip: Ampere In-Depth ------------------------------------------------------
SMS = 108
FP32_CORES_PER_SM = 64
TENSOR_CORES_PER_SM = 4
BOOST_MHZ = 1410
TRANSISTORS_BN = 54.2
DIE_MM2 = 826
PROCESS = "TSMC 7nm N7"
L2_MB = 40
HBM_40GB_GBS = 1555              # "1555 GB/sec", 40 GB HBM2 (Ampere In-Depth)
HBM_80GB_SXM_GBS = 2039          # "2,039 GB/s", 80 GB HBM2e SXM (product page)
TDP_SXM_W = 400                  # "400W" SXM (product page, Table 3)
NVLINK_GBS = 600                 # "NVLink: 600 GB/s" (product page)
PCIE_GBS = 64                    # "PCIe Gen4: 64 GB/s" (product page)

# --- PyTorch's defaults ---------------------------------------------------------------
PYTORCH_TF32_ON_FROM = "1.7"
PYTORCH_TF32_ON_UNTIL = "1.11"
PYTORCH_MATMUL_OFF_FROM = "1.12"
PYTORCH_MEASURED_SPEEDUP = 7     # "the speed is ~7x faster on A100" (10240 x 10240)

BASIS = {
    "FP32_EXPONENT_BITS": "IEEE 754 binary32", "FP32_MANTISSA_BITS": "IEEE 754 binary32",
    "TF32_EXPONENT_BITS": AMPERE, "TF32_MANTISSA_BITS": AMPERE,
    "FP16_EXPONENT_BITS": "IEEE 754 binary16", "FP16_MANTISSA_BITS": "IEEE 754 binary16",
    "FP32_SIGNIFICAND": ARITH, "TF32_SIGNIFICAND": ARITH, "BITS_DROPPED": ARITH,
    "FP64_TFLOPS": AMPERE, "FP64_TC_TFLOPS": AMPERE, "FP32_TFLOPS": AMPERE, "TF32_TFLOPS": AMPERE,
    "TF32_SPARSE_TFLOPS": AMPERE, "FP16_TFLOPS": AMPERE, "INT8_TOPS": AMPERE,
    "SMS": AMPERE, "FP32_CORES_PER_SM": AMPERE, "TENSOR_CORES_PER_SM": AMPERE, "BOOST_MHZ": AMPERE,
    "TRANSISTORS_BN": AMPERE, "DIE_MM2": AMPERE, "PROCESS": AMPERE, "L2_MB": AMPERE,
    "HBM_40GB_GBS": AMPERE, "HBM_80GB_SXM_GBS": PRODUCT, "TDP_SXM_W": PRODUCT,
    "NVLINK_GBS": PRODUCT, "PCIE_GBS": PRODUCT,
    "PYTORCH_TF32_ON_FROM": PYTORCH, "PYTORCH_TF32_ON_UNTIL": PYTORCH,
    "PYTORCH_MATMUL_OFF_FROM": PYTORCH, "PYTORCH_MEASURED_SPEEDUP": PYTORCH,
}
