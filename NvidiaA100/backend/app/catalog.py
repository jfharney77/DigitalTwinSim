"""The A100's formats, units and settings. Prose only; the numbers live in
product.py and every one is read there from NVIDIA's or PyTorch's pages."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="format",
        name="Number formats",
        blurb=L(
            novice="How many binary digits each format keeps, and how fast the A100 can work in it at most.",
            standard="Peak dense rates on the A100 by format (Ampere In-Depth, Table 1).",
            expert="Dense peaks by format.",
        ),
        limits="Peaks are dense; 2:4 structured sparsity doubles the Tensor Core figures.",
        region_ids=["cuda-cores", "tensor-cores"],
        options=[
            CatalogOption(id="fp32", name="FP32", summary="24 significant bits, 19.5 TFLOPS.", details="The FP32 cores; what the program's code says."),
            CatalogOption(id="tf32", name="TF32", summary="11 significant bits, FP32's range, 156 TFLOPS.", details="The Tensor Cores on FP32 data: inputs rounded, FP32 sums, FP32 out."),
            CatalogOption(id="fp16", name="FP16 and BF16", summary="312 TFLOPS.", details="Needs the program to store or cast to 16-bit (mixed precision): a code change, unlike TF32."),
            CatalogOption(id="fp64", name="FP64", summary="9.7 TFLOPS, 19.5 on the Tensor Cores.", details="Double precision for HPC."),
        ],
    ),
    CatalogCategory(
        id="chip",
        name="The chip",
        blurb=L(
            novice="Where the two kinds of math happen: every SM has both ordinary cores and Tensor Cores.",
            standard="108 SMs x (64 FP32 cores + 4 Tensor Cores), 40 MB L2, 1410 MHz boost.",
            expert="108 SM; 64 FP32 + 4 TC each.",
        ),
        limits="54.2 billion transistors, 826 mm2, TSMC 7nm N7.",
        region_ids=["cuda-cores", "tensor-cores", "l2"],
        options=[
            CatalogOption(id="sm", name="Streaming multiprocessors", summary="108.", details="Each holds both kinds of math unit."),
            CatalogOption(id="l2", name="L2 cache", summary="40 MB.", details="Shared by all SMs."),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb=L(
            novice="Two sizes of A100, with different memory. TF32 does not change how much memory a matrix takes.",
            standard="40 GB HBM2 at 1555 GB/s; 80 GB HBM2e at up to 2,039 GB/s (SXM).",
            expert="40 GB/1555, 80 GB/2039 GB/s.",
        ),
        limits="Data stays FP32 in memory on both paths.",
        region_ids=["hbm-left", "hbm-right"],
        options=[
            CatalogOption(id="40gb", name="A100 40 GB", summary="HBM2, 1555 GB/s.", details="The launch part (Ampere In-Depth)."),
            CatalogOption(id="80gb", name="A100 80 GB", summary="HBM2e, 2,039 GB/s SXM.", details="The product page's part; 1,935 GB/s on PCIe."),
        ],
    ),
    CatalogCategory(
        id="setting",
        name="Who picks TF32",
        blurb=L(
            novice="Settings in the software, not lines in the program, decide whether FP32 math runs as TF32.",
            standard="Library defaults choose the path; PyTorch's changed in 1.12 for matmuls only.",
            expert="Defaults decide.",
        ),
        limits="PyTorch also offers fp32_precision ('ieee' or 'tf32') from 2.9; allow_tf32 is to be deprecated.",
        region_ids=["pcie"],
        options=[
            CatalogOption(id="matmul", name="torch.backends.cuda.matmul.allow_tf32", summary="Default False from 1.12.",
                          details="True from 1.7 to 1.11: the same matmul code ran in TF32 then and in FP32 after."),
            CatalogOption(id="cudnn", name="torch.backends.cudnn.allow_tf32", summary="Default True.",
                          details="Convolutions still run in TF32 by default."),
            CatalogOption(id="nvidia", name="NVIDIA's intent", summary="\"no adjustment to user scripts\".",
                          details="TF32 was designed to be on by default with zero code changes."),
        ],
    ),
]
