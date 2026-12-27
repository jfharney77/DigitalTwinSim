"""Dell's rules for the PowerEdge R7615, transcribed as data.

Read on 2026-12-10 from dell.com:

* the US product page ("PowerEdge R7615 Rack Server"): 4th generation AMD
  EPYC; default EPYC 9124 (16 cores, 200 W, DDR5-4800); default 64 GB
  dual-rank RDIMMs at 5600 MT/s with a 6400 MT/s option; front chassis 8 x
  2.5", 8 x 3.5", 12 x 3.5", 16 x 2.5" (default), 24 x 2.5" and EDSFF;
  default riser "Config 2, 6 x8 FH (4x Gen5) + 2 x8 LP"; the NVIDIA A2 as
  the only GPU; default "High Performance Fan x6" and "Standard Heatsink, V2";
  "Starting at" $10,098.99.
* the Installation and Service Manual (ISM): "Memory specifications"
  (12 sockets, 16 GB to 256 GB, 3,072 GB maximum, rated 6400 MT/s, "The
  speed of 6400 MT/s will be clocked down to match the system CPU max DDR
  frequency (1 DPC) at 4800 MT/s", all DIMMs the same type and capacity);
  "System memory guidelines" ("Your system memory is organized into twelve
  channels per processor", one socket per channel, 4800 MT/s at 1 DPC);
  "GPU kit" (the GPU rules below).

The GPU rules are slot, count, fan, heat-sink and chassis rules, not
ambient-class cells, so they are held here as a list of named rules, each
with the sentence it came from, rather than as a
``twinkit.restrictions.Matrix`` (which is for class-by-part ambient tables;
the R7615's thermal restriction matrix was not read for this twin).
``verdict(build)`` returns the first rule a build breaks, or legal.

The population rules (how many of the twelve sockets may be filled) are in
``MEMORY_RULES``, from the ISM's "General memory module installation
guidelines", read on 2026-12-12. The page lists sockets A1 to A12 for one
processor and allows an odd count, so no count from one to twelve is refused;
it warns that an unbalanced or odd build loses performance, and publishes no
figure for the loss, so the twin gives such a build no bandwidth.

Pure: imports only ``typing``.
"""

from __future__ import annotations

from typing import NamedTuple

PRODUCT_URL = "https://www.dell.com/en-us/shop/dell-poweredge-servers/poweredge-r7615-rack-server/spd/poweredge-r7615"  # noqa: E501
MEMORY_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r7615/per7615_ism_pub/memory-specifications?guid=guid-9d04ba79-2941-479f-860f-cd37bc585cef&lang=en-us"  # noqa: E501
GUIDELINES_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r7615/per7615_ism_pub/system-memory-guidelines?guid=guid-37b807a1-d6df-46b8-8887-4708915795fe&lang=en-us"  # noqa: E501
GPU_KIT_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r7615/per7615_ism_pub/gpu-kit?guid=guid-3051b80e-7ce7-4c57-a701-3d2016c1cc64&lang=en-us"  # noqa: E501

INSTALL_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r7615/per7615_ism_pub/general-memory-module-installation-guidelines?guid=guid-10140f55-593e-4511-9407-9db99a1ea3ce&lang=en-us"  # noqa: E501

INSTALL = "ISM, General memory module installation guidelines"
MEMORY = "ISM, Memory specifications"
GUIDELINES = "ISM, System memory guidelines"
GPU_KIT = "ISM, GPU kit"
PRODUCT = "dell.com product page"

# --- Memory ---------------------------------------------------------------
CHANNELS = 12            # "organized into twelve channels per processor"
DIMMS_PER_CHANNEL = 1    # 12 sockets, one per channel
CPU_MAX_MTS = 4800       # "...clocked down to match the system CPU max DDR frequency (1 DPC) at 4800 MT/s"
RATED_MTS = 6400         # memory specifications: rated speed
BYTES_PER_TRANSFER = 8   # a DDR5 channel's 64 data bits (two 32-bit subchannels)
DIMM_LABELS_MTS = (4800, 5600, 6400)   # 5600 (page default) and 6400 (page option); 4800 for comparison
DIMM_SIZES_GB = (16, 32, 64, 96, 128, 256)
CLOCK_DOWN_QUOTE = (
    "The speed of 6400 MT/s will be clocked down to match the system CPU max DDR "
    "frequency (1 DPC) at 4800 MT/s."
)


class Cpu(NamedTuple):
    id: str
    label: str
    cores: int
    tdp_watts: int | None
    source: str


CPUS = (
    Cpu("9124", "AMD EPYC 9124 (the page default)", 16, 200, f"{PRODUCT}: \"AMD EPYC 9124, 3.0GHz, 16C/32T, 64M Cache (200W), DDR5-4800\""),
    Cpu("128c", "A 128-core 4th-gen EPYC (the page's largest option)", 128, None,
        f"{PRODUCT}: processor options up to 128 cores; the model and TDP were not recorded"),
)
CPU_BY_ID = {c.id: c for c in CPUS}

# --- Chassis, risers, GPUs -------------------------------------------------
CHASSIS = {
    "8x25": "8 x 2.5-inch", "8x35": "8 x 3.5-inch", "12x35": "12 x 3.5-inch",
    "16x25": "16 x 2.5-inch (page default)", "24x25": "24 x 2.5-inch", "edsff": "EDSFF",
}

#: Riser configurations. The default (Config 2) is the product page's; the
#: other three are the GPU kit's table, with where it allows double-width GPUs.
RISERS = {
    "rc2": "Config 2: 6 x8 FH (4x Gen5) + 2 x8 LP (page default)",
    "rc3-2": "RC 3-2: R1P (FL) + R2A (HL) + R3B (HL) + R4P (FL)",
    "rc5-2": "RC 5-2: R1R (FL) + R2A (HL) + R3A (FL) + R4P (FL)",
    "rc10-2": "RC 10-2: R1P (FL) + R2A (HL) + R4R (FL)",
}
#: Where each riser configuration takes a double-width GPU, as the kit says.
#: "R1P and R4P supports Double Width (DW) GPU." "The configuration 5-2
#: supports DW GPU only on slots 7 and configuration 10-2 supports DW GPU
#: only on slot 2." Config 2 is not in the kit's table.
DW_POSITIONS = {
    "rc2": (),
    "rc3-2": ("R1P", "R4P"),
    "rc5-2": ("slot 7",),
    "rc10-2": ("slot 2",),
}
MAX_DW = 2
MAX_SW = 8

FANS = {"std": "Standard", "hpr": "High Performance (HPR)", "hpr-gold": "HPR Gold (VHP)"}
HEATSINKS = {"standard": "Standard Heatsink, V2", "l-type": "L-type heat sink with the GPU shroud"}


class Gpu(NamedTuple):
    id: str
    label: str
    width: str      # "single" | "double": the twin's reading of NVIDIA's cards, not Dell's words
    cable: str      # the kit's power cable


GPUS = (
    Gpu("none", "no GPU", "", ""),
    Gpu("a2", "NVIDIA A2", "single", "not required"),
    Gpu("a40", "NVIDIA A40", "double", "2 x 4 (8-position), one per GPU riser"),
    Gpu("h100", "NVIDIA H100", "double", "2 x 6 + 1 x 4 (12-position + 4-sideband), one per GPU riser"),
)
GPU_BY_ID = {g.id: g for g in GPUS}


class Rule(NamedTuple):
    id: str
    text: str     # the rule as Dell words it, quoted where it was quoted
    source: str


RULES = (
    Rule("no-gpu-with-12x35-or-rear",
         "\"12 x 3.5-inch and rear drive configuration systems do not support GPU card.\"", GPU_KIT),
    Rule("max-two-double-width",
         "\"Maximum of two double width GPUs with power cables or a maximum of eight single width GPUs are supported in a system.\"",
         GPU_KIT),
    Rule("max-eight-single-width",
         "\"Maximum of two double width GPUs with power cables or a maximum of eight single width GPUs are supported in a system.\"",
         GPU_KIT),
    Rule("double-width-slots",
         "\"R1P and R4P supports Double Width (DW) GPU.\" \"The configuration 5-2 supports DW GPU only on slots 7 and "
         "configuration 10-2 supports DW GPU only on slot 2.\"", GPU_KIT),
    Rule("hpr-gold-fans",
         "Replace the standard or HPR cooling fans with High performance Gold (VHP) fans; the kit includes six HPR Gold fans.",
         GPU_KIT),
    Rule("l-type-heat-sink",
         "\"All GPU cards require L-type heat sink and GPU shroud, irrespective of the length.\"", GPU_KIT),
)
RULE_BY_ID = {r.id: r for r in RULES}


class Build(NamedTuple):
    """What the reader picks. Defaults: the product page's default build."""

    cpu: str = "9124"
    dimm_mts: int = 5600
    dimm_gb: int = 64
    chassis: str = "16x25"
    rear: bool = False
    riser: str = "rc2"
    gpu: str = "none"
    gpu_count: int = 0
    fans: str = "std"
    heatsink: str = "standard"


def check(build: Build) -> Build:
    """The build, or ``KeyError`` naming the first id the tables do not know."""
    for name, value, allowed in (
        ("cpu", build.cpu, CPU_BY_ID), ("dimm_mts", build.dimm_mts, DIMM_LABELS_MTS),
        ("dimm_gb", build.dimm_gb, DIMM_SIZES_GB), ("chassis", build.chassis, CHASSIS),
        ("riser", build.riser, RISERS), ("gpu", build.gpu, GPU_BY_ID), ("fans", build.fans, FANS),
        ("heatsink", build.heatsink, HEATSINKS),
    ):
        if value not in allowed:
            raise KeyError(f"{name} {value}")
    if not 0 <= build.gpu_count <= 9:
        raise KeyError(f"gpu_count {build.gpu_count}")
    if (build.gpu == "none") != (build.gpu_count == 0):
        raise KeyError("gpu and gpu_count disagree")
    return build


class Verdict(NamedTuple):
    legal: bool
    rule: str          # the first rule broken; "" when legal
    text: str
    source: str
    reason: str        # one plain sentence


def verdict(build: Build) -> Verdict:
    """The first GPU rule the build breaks, in the order a fitter meets them:
    the chassis, the count, the slots, the fans, the heat sinks."""
    build = check(build)
    if build.gpu == "none":
        return Verdict(True, "", "", "", "No GPU: the GPU kit's rules do not apply.")
    gpu = GPU_BY_ID[build.gpu]

    def broken(rule_id: str, reason: str) -> Verdict:
        r = RULE_BY_ID[rule_id]
        return Verdict(False, r.id, r.text, r.source, reason)

    if build.chassis == "12x35" or build.rear:
        where = "the 12 x 3.5-inch chassis" if build.chassis == "12x35" else "rear drives"
        return broken("no-gpu-with-12x35-or-rear", f"GPUs are not supported with {where}.")
    if gpu.width == "double":
        if build.gpu_count > MAX_DW:
            return broken("max-two-double-width", f"{build.gpu_count} double-width GPUs: the system takes two at most.")
        positions = DW_POSITIONS[build.riser]
        if build.gpu_count > len(positions):
            where = ", ".join(positions) if positions else "no position"
            return broken("double-width-slots",
                          f"{RISERS[build.riser].split(':')[0]} takes a double-width GPU in {where}; "
                          f"this build has {build.gpu_count}.")
    elif build.gpu_count > MAX_SW:
        return broken("max-eight-single-width", f"{build.gpu_count} single-width GPUs: the system takes eight at most.")
    if build.fans != "hpr-gold":
        return broken("hpr-gold-fans", f"{FANS[build.fans]} fans: GPUs need the six HPR Gold fans.")
    if build.heatsink != "l-type":
        return broken("l-type-heat-sink", "A standard heat sink: every GPU build needs the L-type heat sink and the shroud.")
    return Verdict(True, "", "", "", f"Legal: {build.gpu_count} x {gpu.label}, power cable {gpu.cable}.")


# --- Memory arithmetic ------------------------------------------------------

def run_mts(label_mts: int, cpu_max_mts: int = CPU_MAX_MTS) -> int:
    """The speed a DIMM runs at: its label, or the processor's ceiling if lower."""
    return min(label_mts, cpu_max_mts)


def peak_gbs(mts: int, channels: int = CHANNELS) -> float:
    """Peak DDR5 bandwidth: channels x MT/s x 8 bytes, in GB/s (10^9)."""
    return round(channels * mts * BYTES_PER_TRANSFER / 1000, 1)


# --- Memory population ------------------------------------------------------

MEMORY_RULES = (
    Rule("any-count-to-twelve", "\"Odd amount of DIMMs per processor allowed.\"", INSTALL),
    Rule("unbalanced-performance-loss",
         "\"Unbalanced or odd memory configuration results in a performance loss and system may not identify "
         "the memory modules being installed,\" \"so always populate memory channels identically with equal "
         "DIMMs for best performance.\"", INSTALL),
    Rule("four-recommended",
         "\"Minimum recommended configuration is to populate four equal memory modules per processor.\"", INSTALL),
    Rule("same-capacity", "\"Mixing different DIMM capacities is not supported.\"", INSTALL),
)
MEMORY_RULE_BY_ID = {r.id: r for r in MEMORY_RULES}
SOCKETS = CHANNELS * DIMMS_PER_CHANNEL
RECOMMENDED_MINIMUM = 4


def allowed_counts() -> tuple[int, ...]:
    """The DIMM counts the page allows with one processor: A1 to A12, odd
    counts included. Allowed is not the same as balanced."""
    return tuple(range(1, SOCKETS + 1))


class Population(NamedTuple):
    count: int
    memory_gb: int
    channels: int
    allowed: bool
    balanced: bool                # every channel filled with the same module
    peak_bandwidth_gbs: float | None   # None: Dell publishes no figure for an unbalanced build
    flag: str                     # id of the rule that warns about this count; "" when none does


def evaluate_population(count: int, dimm_gb: int = 64, label_mts: int = 5600) -> Population:
    """``count`` identical DIMMs, one to a channel."""
    if dimm_gb not in DIMM_SIZES_GB:
        raise KeyError(f"dimm_gb {dimm_gb}")
    if not 0 <= count <= SOCKETS:
        raise KeyError(f"count {count}")
    allowed = count in allowed_counts()
    balanced = count == SOCKETS
    return Population(
        count, count * dimm_gb, count, allowed, balanced,
        peak_gbs(run_mts(label_mts), count) if balanced else None,
        "" if balanced else "unbalanced-performance-loss",
    )
