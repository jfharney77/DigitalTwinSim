"""Default GPU profiles. New dies are data, not code (spec §1, principle 4)."""

from __future__ import annotations

from .models import (
    Bandwidth, GpuProfile, HostLink, Link, Memory, Pdn, PdnStage, Power, SMGrid, TensorSpec, Thermal,
)

# spec_25 power blocks: every idle_w / lane_w / byte_w below is a labeled
# ESTIMATE — teaching numbers, not measurements. What is honest is the fleet
# *ratio*: each real die's derived envelope (idle + lane·lanes + byte·bpc)
# lands near the part's public TDP/TGP anchor named in its comment, and the
# idle floors sit in believable proportion (a few watts on the laptop part,
# tens on the SXM/OAM parts). The generic teaching dies keep Power's model
# defaults, exactly as they keep Bandwidth's.

# spec_30: the generic dies carry no die_id on purpose — they are teaching
# abstractions, not silicon; there is nothing in the anatomy museum to link.
GENERIC_128 = GpuProfile(
    name="Generic-128",
    sm=SMGrid(rows=2, cols=4),  # 8 SMs
    cores_per_sm=SMGrid(rows=4, cols=4),  # 16 cores/SM -> 128 lanes
    memory=Memory(stacks=2, label="HBM"),
    has_l2_bus=True,
)

GENERIC_512 = GpuProfile(
    name="Generic-512",
    sm=SMGrid(rows=4, cols=4),  # 16 SMs
    cores_per_sm=SMGrid(rows=4, cols=8),  # 32 cores/SM -> 512 lanes
    memory=Memory(stacks=4, label="HBM"),
    has_l2_bus=True,
)

# The user's real die (spec_07): AD107, Ada Lovelace — 24 SMs x 128 FP32 cores.
# Geometry matches what the driver reports (nvidia-smi sees 24 SMs / 8 GB), so
# the live CUDA mode (spec_08) can light the same tiles the hardware schedules
# blocks onto. Bandwidth is illustrative like everything else, but its *ratio*
# is honest: a 128-bit GDDR6 laptop bus next to strong Ada compute puts the
# roofline ridge point far right of the generic dies — this die goes
# memory-bound at much smaller sizes.
RTX_4060_LAPTOP = GpuProfile(
    name="RTX-4060-Laptop",
    sm=SMGrid(rows=4, cols=6),  # 24 SMs, as on AD107
    cores_per_sm=SMGrid(rows=8, cols=16),  # 128 lanes/SM -> 3072 total
    memory=Memory(stacks=2, label="GDDR6 128-bit"),
    has_l2_bus=True,  # rendered as "L2" — AD107's outsized 32 MB is the point
    # spec_30: no die_id — anatomy.py has no AD107 entry, so the machine's own
    # die is the one floorplan we cannot show. The gap stays visible in the
    # atlas (test_atlas.py pins it) until an AD107 die lands as its own spec.
    bandwidth=Bandwidth(bytes_per_cycle=4, macs_per_cycle=8),
    # spec_24: explicit Ada residency limits (= the model defaults) so lesson
    # 00's device-query reality-check has a pinned counterpart.
    max_threads_per_sm=1536,
    max_blocks_per_sm=24,
    warp_size=32,
    # spec_23: Ada's 4th-gen tensor cores (4 per SM). fp32 is deliberately
    # absent — the scalar path is fp32's home; TF32 is out of scope. Ratios
    # follow NVIDIA's Ada whitepaper dense-throughput table: fp16 2x fp32
    # FLOPS becomes 4x MACs/cycle here (illustrative scale), int8/fp8 = 2x
    # fp16. No fp4 — that dtype is a Blackwell-era property of the die.
    tensor=TensorSpec(
        units_per_sm=4,
        multipliers={"fp16": 4.0, "int8": 8.0, "fp8": 8.0},
    ),
    # spec_25 (estimates): anchor is the 4060 Laptop's ~35–115 W configurable
    # TGP — envelope 5 + 0.02·3072 + 3·4 ≈ 78 W, a laptop-class ceiling with
    # a laptop-class single-digit idle floor.
    power=Power(idle_w=5.0, lane_w=0.02, byte_w=3.0),
    # DCI-044: 100 KB per SM, compute capability 8.9 (SMEM_SOURCES).
    smem_bytes_per_sm=100 * 1024,
)

# --- The wider fleet ---------------------------------------------------------
# Real dies as data. SM counts match the shipping parts (that is the number the
# die view draws and the live mode keys on); lanes per SM are *representative*
# (real SMs have 128 FP32 lanes / real CUs have 64 SPs — drawing thousands of
# rects per state violates the scope guardrail, and above 512 lanes the UI is
# in per-SM dense mode anyway). Bandwidth numbers are illustrative; their
# *ratios* are honest, scaled so each die's ridge point (macs/bytes) orders
# the same way the real parts' FP32-per-byte figures do (~1/10 of real MAC/B):
# RTX 5090 > RTX 4060 > MI300X > H100 > B300.

H100_SXM = GpuProfile(
    name="H100-SXM",
    die_id="gh100",  # spec_30: the anatomy tab's GH100 floorplan is this die
    sm=SMGrid(rows=12, cols=11),  # 132 SMs enabled on H100 SXM (144 physical)
    cores_per_sm=SMGrid(rows=4, cols=8),  # 32 representative lanes (real: 128)
    memory=Memory(stacks=5, label="HBM3"),  # 5 of 6 stacks enabled, ~3.35 TB/s
    has_l2_bus=True,
    bandwidth=Bandwidth(bytes_per_cycle=16, macs_per_cycle=16),  # ridge 1.0
    # spec_24: Hopper's real per-SM residency ceilings (vs Ada's 1536/24).
    max_threads_per_sm=2048,
    max_blocks_per_sm=32,
    # spec_23: Hopper's 4th-gen tensor cores. Per NVIDIA's H100 datasheet the
    # dense ratios are bf16 = fp16, fp8 = int8 = 2x fp16 — and nothing below
    # fp8: fp4 does not exist on this die, which is half the lesson.
    tensor=TensorSpec(
        units_per_sm=4,
        multipliers={"fp16": 4.0, "bf16": 4.0, "int8": 8.0, "fp8": 8.0},
    ),
    # spec_25 (estimates): anchor is the H100 SXM's 700 W TDP — envelope
    # 60 + 0.13·4224 + 6·16 ≈ 705 W, with a tens-of-watts SXM idle floor.
    power=Power(idle_w=60.0, lane_w=0.13, byte_w=6.0),
    # spec_27: NVLink 4 at 900 GB/s. Illustrative rate; the honest ratio is
    # that NVLink 5 (B300) is exactly 2x, and both sit far below HBM's
    # bytes_per_cycle — the link crosses the board, HBM sits on package.
    link=Link(label="NVLink4", bytes_per_cycle=4),
    # DCI-044: 228 KB per SM, compute capability 9.0 (SMEM_SOURCES).
    smem_bytes_per_sm=228 * 1024,
)

B300_ULTRA = GpuProfile(
    name="B300-Blackwell-Ultra",
    die_id="gb300",  # spec_30
    sm=SMGrid(rows=10, cols=16),  # 160 SMs — both reticle-limited dies, fully enabled
    cores_per_sm=SMGrid(rows=4, cols=8),  # 32 representative lanes (real: 128)
    memory=Memory(stacks=8, label="HBM3e"),  # 288 GB, ~8 TB/s
    has_l2_bus=True,
    bandwidth=Bandwidth(bytes_per_cycle=24, macs_per_cycle=12),  # ridge 0.5:
    # HBM3e grew faster than FP32 — the hardest die here to leave memory-bound
    # spec_24: datacenter Blackwell keeps Hopper's 2048/32 residency ceilings.
    max_threads_per_sm=2048,
    max_blocks_per_sm=32,
    # spec_23: 5th-gen tensor cores. Per NVIDIA's Blackwell Ultra datasheet
    # the dense ladder is fp16 -> fp8 -> fp4, each rung ~2x the last — and
    # this is the ONLY die here that declares fp4. Blackwell Ultra dropped
    # int8 tensor throughput to token rates (fp8 is the quantized path), so
    # int8 is deliberately absent.
    tensor=TensorSpec(
        units_per_sm=4,
        multipliers={"fp16": 4.0, "bf16": 4.0, "fp8": 8.0, "fp4": 16.0},
    ),
    # spec_25 (estimates): anchor is Blackwell Ultra's ~1.4 kW per-GPU
    # envelope — 90 + 0.22·5120 + 8·24 ≈ 1408 W. HBM3e's byte_w is the
    # fleet's highest: 8 stacks moving 24 B/cycle is where this die's
    # power increasingly goes.
    power=Power(idle_w=90.0, lane_w=0.22, byte_w=8.0),
    # spec_27: NVLink 5 at 1.8 TB/s = exactly 2x H100's NVLink 4 (900 GB/s) —
    # the one ratio this Link block exists to keep honest.
    link=Link(label="NVLink5", bytes_per_cycle=8),
    # DCI-044: 228 KB per SM, compute capability 10.3 (SMEM_SOURCES).
    smem_bytes_per_sm=228 * 1024,
)

RTX_5090 = GpuProfile(
    name="RTX-5090",
    die_id="gb202",  # spec_30
    sm=SMGrid(rows=10, cols=17),  # 170 SMs enabled on the 5090 (GB202: 192)
    cores_per_sm=SMGrid(rows=4, cols=8),  # 32 representative lanes (real: 128)
    memory=Memory(stacks=2, label="GDDR7 512-bit"),  # ~1.79 TB/s, off-package
    has_l2_bus=True,
    bandwidth=Bandwidth(bytes_per_cycle=8, macs_per_cycle=22),  # ridge 2.75 —
    # the 4060's laptop story at flagship scale: compute grows faster than GDDR
    # spec_23: consumer Blackwell (GB202) 5th-gen tensor cores. fp8 = int8 =
    # 2x fp16 per the RTX Blackwell whitepaper; fp4 stays exclusive to the
    # B300 here (the teaching contrast this fleet exists for).
    tensor=TensorSpec(
        units_per_sm=4,
        multipliers={"fp16": 4.0, "int8": 8.0, "fp8": 8.0},
    ),
    # spec_25 (estimates): anchor is the RTX 5090's 575 W TGP — envelope
    # 30 + 0.093·5440 + 5·8 ≈ 576 W; consumer idle floor below the SXM parts.
    power=Power(idle_w=30.0, lane_w=0.093, byte_w=5.0),
    # DCI-044: 100 KB per SM, compute capability 12.0 (SMEM_SOURCES).
    smem_bytes_per_sm=100 * 1024,
)

MI300X = GpuProfile(
    name="MI300X",
    die_id="mi300x",  # spec_30
    sm=SMGrid(rows=16, cols=19),  # 304 CUs (8 XCD chiplets x 38)
    cores_per_sm=SMGrid(rows=4, cols=4),  # 16 representative lanes (real: 64 SPs)
    memory=Memory(stacks=8, label="HBM3"),  # 192 GB, ~5.3 TB/s
    has_l2_bus=True,  # rendered as "L2" — stands in for the 256 MB Infinity Cache
    bandwidth=Bandwidth(bytes_per_cycle=16, macs_per_cycle=24),  # ridge 1.5
    # spec_24: CDNA 3 per-CU ceilings — 2048 threads / 32 workgroups, and AMD's
    # 64-wide wavefront where NVIDIA has the 32-wide warp.
    max_threads_per_sm=2048,
    max_blocks_per_sm=32,
    warp_size=64,
    # spec_23: CDNA 3 matrix cores (4 per CU). Per AMD's MI300X datasheet the
    # dense ratios are bf16 = fp16, fp8 = int8 = 2x fp16; no fp4 on CDNA 3.
    tensor=TensorSpec(
        units_per_sm=4,
        multipliers={"fp16": 4.0, "bf16": 4.0, "int8": 8.0, "fp8": 8.0},
    ),
    # spec_25 (estimates): anchor is the MI300X OAM's 750 W TDP — envelope
    # 65 + 0.121·4864 + 6·16 ≈ 750 W, idle floor in the H100's neighborhood.
    power=Power(idle_w=65.0, lane_w=0.121, byte_w=6.0),
    # DCI-044: 64 KiB of LDS per CU (SMEM_SOURCES).
    smem_bytes_per_sm=64 * 1024,
    # spec_27: no link yet, per the spec's own wording — "MI300X may carry an
    # Infinity-Fabric link later". Until it does, gpus=2 refuses here too.
)

# --- TI-001: host links --------------------------------------------------------
# A table beside the profiles (the PDN pattern), so GpuProfile and every answer
# that echoes it keep their bytes. A profile with no entry refuses
# operands="host". H100 figures read 2026-12-12:
#   https://www.nvidia.com/en-us/data-center/h100/  (SXM: 67 TFLOPS FP32,
#     3.35 TB/s memory, PCIe Gen5 128 GB/s)
#   https://developer.nvidia.com/blog/nvidia-hopper-architecture-in-depth/
#     (128 GB/s is both directions: 64 each way)
# 63 GB/s is the one-direction line rate (32 GT/s x 16 lanes x 128/130 / 8);
# measured copies are lower. RTX 4060 Laptop memory read the same day:
#   https://www.notebookcheck.net/NVIDIA-GeForce-RTX-4060-Laptop-GPU-Benchmarks-and-Specs.675692.0.html
HOST_LINKS: dict[str, HostLink] = {
    H100_SXM.name: HostLink(
        label="PCIe 5.0 x16 to an x86 host",
        ratio_to_memory=63.0 / 3350.0,
        link_gb_s=63.0,
        memory_gb_s=3350.0,
        fp32_tmacs=33.5,
        source=(
            "NVIDIA H100 SXM: 3.35 TB/s memory, 67 TFLOPS FP32, PCIe Gen5; 63 GB/s "
            "is the x16 line rate one way. A Grace host links by NVLink-C2C instead, "
            "which this entry does not describe."
        ),
    ),
    RTX_4060_LAPTOP.name: HostLink(
        label="PCIe 4.0 x8 (estimate)",
        ratio_to_memory=15.75 / 256.0,
        link_gb_s=15.75,
        memory_gb_s=256.0,
        source=(
            "estimate: eight PCIe 4.0 lanes (15.75 GB/s one way; public listings "
            "disagree on x8 or x16 and laptop designs vary) against 256 GB/s of "
            "128-bit GDDR6"
        ),
    ),
}

# --- DCI-001: thermal networks (all estimates; reasoning below) -------------
THERMAL: dict[str, Thermal] = {
    "Generic-128": Thermal(cooling="air", r_ds=0.15, r_sa=0.6, c_die=20.0,
                           c_sink=120.0, t_ambient=30.0, t_throttle=85.0),
    "Generic-512": Thermal(cooling="air", r_ds=0.05, r_sa=0.2, c_die=40.0,
                           c_sink=300.0, t_ambient=30.0, t_throttle=85.0),
    "RTX-4060-Laptop": Thermal(cooling="air", r_ds=0.2, r_sa=0.6, c_die=15.0,
                               c_sink=100.0, t_ambient=35.0, t_throttle=87.0),
    "H100-SXM": Thermal(cooling="liquid", r_ds=0.04, r_sa=0.02, c_die=60.0,
                        c_sink=400.0, t_ambient=35.0, t_throttle=87.0),
    "B300-Blackwell-Ultra": Thermal(cooling="liquid", r_ds=0.02, r_sa=0.012,
                                    c_die=80.0, c_sink=500.0, t_ambient=30.0,
                                    t_throttle=87.0),
    "RTX-5090": Thermal(cooling="air", r_ds=0.04, r_sa=0.045, c_die=50.0,
                        c_sink=600.0, t_ambient=30.0, t_throttle=87.0),
    "MI300X": Thermal(cooling="air", r_ds=0.03, r_sa=0.04, c_die=60.0,
                      c_sink=900.0, t_ambient=30.0, t_throttle=90.0),
}

# Every thermal value is an estimate; this is the reasoning per profile (the
# README's "Die temperature (DCI-001)" section carries the derivation).
THERMAL_SOURCES: dict[str, str] = {
    "Generic-128": (
        "estimate: a teaching die with a small air cooler, sized so its ~90 W "
        "envelope settles above its 85 C limit at full load (R total 0.75 K/W) "
        "and the throttle shows on the default die"
    ),
    "Generic-512": (
        "estimate: a teaching die with a larger air cooler (R total 0.25 K/W) "
        "for its ~280 W envelope; it too settles above 85 C at full load"
    ),
    "RTX-4060-Laptop": (
        "estimate: a laptop GPU sharing heat pipes and fans with the CPU; "
        "R_sa 0.6 K/W puts ~45 K across the cooler at ~75 W, as laptop GPUs "
        "commonly run in the 80s C; inlet 35 C inside the chassis; C_sink "
        "100 J/K for roughly 100 g of copper pipes and aluminium fins; "
        "R_ds 0.2 K/W for a small (~160 mm2) die"
    ),
    "H100-SXM": (
        "estimate: a liquid cold plate (the spec's 'SXM with a liquid-cooled "
        "sink'); R_ds 0.04 K/W for a large (~800 mm2) die through package and "
        "interface, R_sa 0.02 K/W plate to 35 C water, C_sink 400 J/K for about "
        "1 kg of copper and water; full load settles near 75 C"
    ),
    "B300-Blackwell-Ultra": (
        "estimate: liquid-cooled like the rack it ships in; two reticle dies "
        "spread ~1.4 kW, so R_ds 0.02 K/W and R_sa 0.012 K/W to 30 C water; "
        "full load settles near 71 C"
    ),
    "RTX-5090": (
        "estimate: a large triple-fan air cooler, R_sa 0.045 K/W at ~575 W "
        "(about 26 K across the cooler), C_sink 600 J/K for ~1.5 kg of "
        "aluminium and copper; inlet 30 C case air; settles near 78 C"
    ),
    "MI300X": (
        "estimate: an air-cooled OAM module in a server with high airflow; "
        "R_sa 0.04 K/W at ~750 W, inlet 30 C, a 90 C limit; settles near 80 C"
    ),
}

PROFILES: dict[str, GpuProfile] = {
    GENERIC_128.name: GENERIC_128,
    GENERIC_512.name: GENERIC_512,
    RTX_4060_LAPTOP.name: RTX_4060_LAPTOP,
    H100_SXM.name: H100_SXM,
    B300_ULTRA.name: B300_ULTRA,
    RTX_5090.name: RTX_5090,
    MI300X.name: MI300X,
}

# DCI-001: attach the thermal blocks (kept in one table above so every
# value sits beside its reasoning).
PROFILES = {
    name: p.model_copy(update={"thermal": THERMAL[name]}) for name, p in PROFILES.items()
}
GENERIC_128 = PROFILES[GENERIC_128.name]
GENERIC_512 = PROFILES[GENERIC_512.name]
RTX_4060_LAPTOP = PROFILES[RTX_4060_LAPTOP.name]
H100_SXM = PROFILES[H100_SXM.name]
B300_ULTRA = PROFILES[B300_ULTRA.name]
RTX_5090 = PROFILES[RTX_5090.name]
MI300X = PROFILES[MI300X.name]

DEFAULT_PROFILE = GENERIC_128

# --- DCI-118: power-delivery ladders (all illustrative; reasoning below) -------
# The H100-class ladder is DCI-118's: three stages chosen so the three droops
# fall in the bands the literature describes (first droop, die capacitance
# against package inductance, 50-150 MHz; second 1-10 MHz; third far lower:
# Das, "Power Delivery Networks 101", Arm Research, 2018), with the board
# stages at or below the target impedance and the die stage eleven times
# above it, which is the usual situation: a board can be designed to a
# target, the die's capacitance is what it is. The regulator stage is a
# passive stand-in for a control loop the twin does not model. Waking the
# lanes over a ramp rather than at once is how power-gated designs keep the
# wake-up rush current down (Shi and Li, Synopsys, SOCC 2007: switch cells
# daisy-chained so they turn on gradually; too short a delay and the rush
# current is large, too long and wake-up is slow). Read 2026-12-10:
#   https://developer.arm.com/community/arm-research/b/articles/posts/power-delivery-networks-101
#   https://www.synopsys.com/apps/docs/pdfs/sps/programmable_wakeup_soc07.pdf
PDN_H100_STAGES = (
    PdnStage(name="regulator and bulk", l_h=20e-12, r_ohm=20e-6, c_f=20e-3, esr_ohm=19e-6),
    PdnStage(name="package and board", l_h=3e-12, r_ohm=10e-6, c_f=1e-3, esr_ohm=33e-6),
    PdnStage(name="die and package", l_h=1e-12, r_ohm=10e-6, c_f=2.5e-6, esr_ohm=0.2e-3),
)
PDN_H100_VDD = 0.80
PDN_H100_AMPS = H100_SXM.power.lane_w * H100_SXM.total_cores() / PDN_H100_VDD


def _resized(vdd: float, profile: GpuProfile) -> Pdn:
    """The H100 ladder redesigned for another die: a board is designed to a
    target impedance eps V / dI, so every impedance scales by
    (V / V_H100) / (dI / dI_H100) (L, R and ESR by that factor, C by its
    inverse, which keeps every resonance where it was). A full-die edge then
    sags the same fraction of the rail on every die: the ladders differ in
    amps, not in the lesson, and nothing here is a fact about any one part."""
    amps = profile.power.lane_w * profile.total_cores() / vdd
    q = (vdd / PDN_H100_VDD) / (amps / PDN_H100_AMPS)
    return Pdn(vdd_v=vdd, stages=[
        st.model_copy(update={"l_h": st.l_h * q, "r_ohm": st.r_ohm * q,
                              "c_f": st.c_f / q, "esr_ohm": st.esr_ohm * q})
        for st in PDN_H100_STAGES
    ])


PDN: dict[str, Pdn] = {
    "H100-SXM": Pdn(vdd_v=PDN_H100_VDD, stages=list(PDN_H100_STAGES)),
    "B300-Blackwell-Ultra": _resized(0.80, B300_ULTRA),
    "MI300X": _resized(0.80, MI300X),
    "RTX-5090": _resized(0.90, RTX_5090),
    "RTX-4060-Laptop": _resized(0.90, RTX_4060_LAPTOP),
}

PDN_SOURCES: dict[str, str] = {
    "H100-SXM": (
        "illustrative: DCI-118's H100-class ladder (1 pH / 2.5 uF die stage at "
        "100.7 MHz, 3 pH / 1 mF package and board at 2.91 MHz, 20 pH / 20 mF "
        "regulator stand-in at 252 kHz) on an illustrative 0.80 V rail; NVIDIA "
        "publishes neither the core voltage nor the PDN"
    ),
    "B300-Blackwell-Ultra": (
        "illustrative: the H100 ladder resized to this die's full-die current "
        "(1,126 W / 0.80 V) at the same target-impedance ratio"
    ),
    "MI300X": (
        "illustrative: the H100 ladder resized to this die's full-die current "
        "(589 W / 0.80 V) at the same target-impedance ratio"
    ),
    "RTX-5090": (
        "illustrative: the H100 ladder resized to 506 W on an illustrative "
        "0.90 V consumer rail at the same target-impedance ratio"
    ),
    "RTX-4060-Laptop": (
        "illustrative: the H100 ladder resized to 61 W on an illustrative "
        "0.90 V rail at the same target-impedance ratio"
    ),
}

# --- DCI-044: where each smem_bytes_per_sm comes from ------------------------
# NVIDIA's "Memory Information per Compute Capability" table gives the maximum
# shared memory per SM by compute capability: 100 KB at 8.9 and 12.x, 228 KB
# at 9.0, 10.0 and 10.3 (read 2026-12-05):
#   https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/compute-capabilities.html
# NVIDIA's CUDA GPUs list maps the parts to compute capabilities: H100 9.0,
# B300 10.3, GeForce RTX 5090 12.0, GeForce RTX 4060 8.9 (the list names the
# desktop card; the laptop part is the same Ada AD107 generation):
#   https://developer.nvidia.com/cuda-gpus
# AMD's GPU hardware specifications table lists MI300X with 64 KiB of LDS
# (local data share, AMD's per-CU shared memory) and 304 CUs:
#   https://rocm.docs.amd.com/en/latest/reference/gpu-arch-specs.html
SMEM_SOURCES: dict[str, list[str]] = {
    RTX_4060_LAPTOP.name: [
        "https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/compute-capabilities.html",
        "https://developer.nvidia.com/cuda-gpus",
    ],
    H100_SXM.name: [
        "https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/compute-capabilities.html",
        "https://developer.nvidia.com/cuda-gpus",
    ],
    B300_ULTRA.name: [
        "https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/compute-capabilities.html",
        "https://developer.nvidia.com/cuda-gpus",
    ],
    RTX_5090.name: [
        "https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/compute-capabilities.html",
        "https://developer.nvidia.com/cuda-gpus",
    ],
    MI300X.name: [
        "https://rocm.docs.amd.com/en/latest/reference/gpu-arch-specs.html",
    ],
}

# --- spec_30: the profile↔die atlas ------------------------------------------
# The reverse map is DERIVED from PROFILES at import time, never authored
# twice (test_atlas.py pins injectivity and both unmapped sets by name —
# anatomy is a museum, the simulator is a bench; the museum may be bigger).
DIE_TO_PROFILE: dict[str, str] = {
    p.die_id: p.name for p in PROFILES.values() if p.die_id is not None
}

# Substrings a live session's reported device name is checked against, so the
# Live tab can badge a recording with its die's anatomy (e.g. the lesson-07
# goldens report "NVIDIA H100 80GB HBM3" / "NVIDIA B300 288GB HBM3e").
# Served by GET /api/atlas — the frontend hardcodes nothing.
DEVICE_MATCHES: dict[str, list[str]] = {
    H100_SXM.name: ["H100"],
    B300_ULTRA.name: ["B300", "GB300"],
    RTX_5090.name: ["RTX 5090"],
    MI300X.name: ["MI300X"],
}
