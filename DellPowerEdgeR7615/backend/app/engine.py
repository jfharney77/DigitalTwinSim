"""Pure engine for the Dell PowerEdge R7615.

``judge(build)`` answers for one build: the speed its DIMMs run at, the peak
memory bandwidth that gives, and the GPU kit's verdict. ``simulate()`` is the
story trace: the product page's default build, its DIMMs training at the
processor's speed, the 6400 MT/s upgrade that changes nothing, what each core
gets, and then two double-width GPUs walked through the kit's rules until
they are legal, and a third that is not. No FastAPI, no IO, no clock, no
randomness (AST-checked).

    run speed  = min(DIMM label, 4800 MT/s)            (the manual's sentence)
    peak GB/s  = 12 channels x run speed x 8 bytes      (DDR5, one DIMM per channel)

Every figure is Dell's (rules.py) except the 8 bytes per transfer, which is
DDR5's 64-bit channel, and the per-core division, which is arithmetic. Peak
bandwidth is not achieved bandwidth; the twin says so wherever it shows one.
"""

from __future__ import annotations

from .leveling import L
from .models import AssembleState, BuildRequest, BuildVerdict
from .rules import (
    CHANNELS,
    CLOCK_DOWN_QUOTE,
    CPU_BY_ID,
    CPU_MAX_MTS,
    GPU_BY_ID,
    Build,
    check,
    peak_gbs,
    run_mts,
    verdict,
)

DEFAULT = Build()
DIMMS = [f"dimm-{c}" for c in "abcdefghijkl"]


def judge(build: Build) -> BuildVerdict:
    build = check(build)
    cpu = CPU_BY_ID[build.cpu]
    run = run_mts(build.dimm_mts)
    peak = peak_gbs(run)
    label = peak_gbs(build.dimm_mts)
    v = verdict(build)
    return BuildVerdict(
        build=BuildRequest(**build._asdict()), cores=cpu.cores,
        dimm_label_mts=build.dimm_mts, dimm_run_mts=run, channels=CHANNELS,
        memory_gb=CHANNELS * build.dimm_gb, peak_bandwidth_gbs=peak, label_bandwidth_gbs=label,
        bandwidth_lost_to_label_gbs=round(label - peak, 1), per_core_gbs=round(peak / cpu.cores, 1),
        legal=v.legal, rule=v.rule, rule_text=v.text, rule_source=v.source, reason=v.reason,
        cable=GPU_BY_ID[build.gpu].cable,
    )


#: The story's builds, in order (phase, build).
PAGE_DEFAULT = Build()
UPGRADE = Build(dimm_mts=6400)
BIG_CPU = Build(dimm_mts=6400, cpu="128c")
GPU_12X35 = Build(dimm_mts=6400, chassis="12x35", riser="rc3-2", gpu="h100", gpu_count=2)
GPU_DEFAULT_FANS = GPU_12X35._replace(chassis="16x25")
GPU_LEGAL = GPU_DEFAULT_FANS._replace(fans="hpr-gold", heatsink="l-type")
GPU_THIRD = GPU_LEGAL._replace(gpu_count=3)

STORY = [
    ("default-build", PAGE_DEFAULT), ("memory-trains", PAGE_DEFAULT), ("upgrade-6400", UPGRADE),
    ("per-core", BIG_CPU), ("gpu-chassis", GPU_12X35), ("gpu-fans", GPU_DEFAULT_FANS),
    ("gpu-legal", GPU_LEGAL), ("gpu-third", GPU_THIRD),
]


def _state(step: int, phase: str, label: str, description: str, regions: list[str], build: Build,
           elapsed: int, cost: int = 1) -> AssembleState:
    j = judge(build)
    return AssembleState(
        step=step, phase=phase, label=label, description=description, active_regions=regions,
        build=j.build, cores=j.cores, dimm_label_mts=j.dimm_label_mts,
        dimm_run_mts=j.dimm_run_mts if step >= 1 else 0,
        peak_bandwidth_gbs=j.peak_bandwidth_gbs if step >= 1 else 0.0,
        label_bandwidth_gbs=j.label_bandwidth_gbs if step >= 1 else 0.0,
        bandwidth_lost_to_label_gbs=j.bandwidth_lost_to_label_gbs if step >= 1 else 0.0,
        per_core_gbs=j.per_core_gbs if step >= 1 else 0.0,
        gpus=build.gpu_count, legal=j.legal, rule=j.rule, rule_text=j.rule_text,
        elapsed_seconds=elapsed, cycle_cost=cost,
    )


def simulate() -> list[AssembleState]:
    """The story trace, as pure data."""
    d = judge(PAGE_DEFAULT)
    u = judge(UPGRADE)
    big = judge(BIG_CPU)
    g12, gfan, gok, g3 = (judge(b) for b in (GPU_12X35, GPU_DEFAULT_FANS, GPU_LEGAL, GPU_THIRD))
    risers = ["riser1", "riser4"]
    steps = [
        _state(0, "default-build", "The page's default build: one EPYC 9124, twelve 5600 MT/s DIMMs",
               L(
                   novice=(
                       "This is the R7615 as Dell's web page builds it before you change "
                       "anything: one AMD EPYC 9124 processor with 16 cores, twelve 64 GB "
                       "memory sticks labelled 5600 MT/s (millions of transfers a second), "
                       "sixteen small drive bays at the front, six fans and a standard heat "
                       "sink. The memory sticks plug into twelve slots, one for each of the "
                       "processor's twelve memory channels."
                   ),
                   standard=(
                       "The configurator's default: EPYC 9124 (16 cores, 200 W, listed as "
                       "DDR5-4800), 12 x 64 GB RDIMMs at 5600 MT/s, 16 x 2.5-inch chassis, "
                       "riser Config 2, six High Performance fans, Standard Heatsink V2. "
                       "Twelve slots, one per channel."
                   ),
                   expert="Default: 9124, 12 x 64 GB 5600 RDIMM, 16 x 2.5-inch, RC2, HPF x6, STD HSK.",
               ),
               ["cpu", *DIMMS, "drives"], PAGE_DEFAULT, 0),
        _state(1, "memory-trains",
               f"The 5600 MT/s DIMMs train at {d.dimm_run_mts}: {d.peak_bandwidth_gbs:g} GB/s peak",
               L(
                   novice=(
                       f"When the server starts, the processor and the memory agree on a "
                       f"speed. The sticks say 5600, but this processor can only drive its "
                       f"memory at {CPU_MAX_MTS}, so they all run at {CPU_MAX_MTS}. Twelve "
                       f"channels, each moving 8 bytes per transfer at that speed, give "
                       f"{d.peak_bandwidth_gbs:g} gigabytes a second at the very most."
                   ),
                   standard=(
                       f"Dell's manual: \"{CLOCK_DOWN_QUOTE}\" So 5600 runs at "
                       f"{d.dimm_run_mts}, and 12 channels x {d.dimm_run_mts / 1000:g} GT/s x "
                       f"8 B = {d.peak_bandwidth_gbs:g} GB/s peak (not achieved bandwidth)."
                   ),
                   expert=f"Trains at {d.dimm_run_mts} MT/s; 12 x 4.8 x 8 = {d.peak_bandwidth_gbs:g} GB/s peak.",
               ),
               DIMMS, PAGE_DEFAULT, 60),
        _state(2, "upgrade-6400",
               f"6400 MT/s DIMMs: the label rises, the speed stays at {u.dimm_run_mts}",
               L(
                   novice=(
                       f"The page also offers 6400 MT/s sticks. They are faster on the label, "
                       f"but this processor still drives them at {u.dimm_run_mts}. The memory "
                       f"gets exactly the same {u.peak_bandwidth_gbs:g} GB/s as before. If the "
                       f"sticks ran at their label it would be {u.label_bandwidth_gbs:g}; the "
                       f"difference, {u.bandwidth_lost_to_label_gbs:g} GB/s, is paid for and "
                       f"never used. The speed on the label is not the speed it runs at."
                   ),
                   standard=(
                       f"With 6400 MT/s DIMMs the label is 33 % higher and the speed is the "
                       f"same {u.dimm_run_mts}: {u.peak_bandwidth_gbs:g} GB/s peak, against "
                       f"{u.label_bandwidth_gbs:g} GB/s at the label's speed. "
                       f"{u.bandwidth_lost_to_label_gbs:g} GB/s of the label is never used. "
                       f"The processor sets the memory speed, not the DIMM."
                   ),
                   expert=(
                       f"6400 label, {u.dimm_run_mts} run: {u.peak_bandwidth_gbs:g} vs "
                       f"{u.label_bandwidth_gbs:g} GB/s; {u.bandwidth_lost_to_label_gbs:g} unused."
                   ),
               ),
               ["cpu", *DIMMS], UPGRADE, 120, cost=3),
        _state(3, "per-core",
               f"Per core: {d.per_core_gbs:g} GB/s on 16 cores, {big.per_core_gbs:g} on 128",
               L(
                   novice=(
                       f"All the processor's cores share that memory. With the default 16 "
                       f"cores, each one gets about {d.per_core_gbs:g} GB/s at most. With the "
                       f"biggest processor on the page, 128 cores, each gets only "
                       f"{big.per_core_gbs:g}. The memory stays the same; the number of cores "
                       f"sharing it changes."
                   ),
                   standard=(
                       f"{big.peak_bandwidth_gbs:g} GB/s shared by the cores: "
                       f"{d.per_core_gbs:g} GB/s each on the 16-core 9124, "
                       f"{big.per_core_gbs:g} GB/s each on a 128-core part. Peak figures."
                   ),
                   expert=f"Per core: {d.per_core_gbs:g} (16C) vs {big.per_core_gbs:g} (128C) GB/s peak.",
               ),
               ["cpu"], BIG_CPU, 150),
        _state(4, "gpu-chassis", "Two double-width GPUs in the 12 x 3.5-inch chassis: refused",
               L(
                   novice=(
                       "Now add two large graphics cards, NVIDIA H100s, in the 12-bay chassis "
                       "built for big 3.5-inch disks. Dell's GPU instructions say no: this "
                       "chassis, and any build with drives at the back, does not take GPU cards."
                   ),
                   standard=(
                       f"Two H100s (double width) in the 12 x 3.5-inch chassis. The GPU kit: "
                       f"{g12.rule_text} Refused before fans or heat sinks come into it."
                   ),
                   expert="2 x H100 in 12 x 3.5-inch: refused (GPU kit chassis rule).",
               ),
               ["drives", *risers], GPU_12X35, 240),
        _state(5, "gpu-fans", "The same GPUs in 16 x 2.5-inch with the default fans: refused",
               L(
                   novice=(
                       "Move to the 16-bay chassis for small drives and the chassis rule is "
                       "met. The next rule is the fans: GPUs need the strongest fans Dell "
                       "makes for this server, called HPR Gold, and the default ones are not "
                       "enough."
                   ),
                   standard=(
                       f"16 x 2.5-inch passes the chassis rule; riser RC 3-2 has two "
                       f"double-width positions (R1P and R4P). The next rule fails: "
                       f"{gfan.reason}"
                   ),
                   expert="16 x 2.5-inch, RC 3-2: chassis and slots pass; fans fail (HPR Gold required).",
               ),
               ["fans", *risers], GPU_DEFAULT_FANS, 300),
        _state(6, "gpu-legal", "HPR Gold fans and L-type heat sinks: the build is legal",
               L(
                   novice=(
                       "Swap in the six HPR Gold fans and the special L-shaped heat sink with "
                       "its air guide, and every rule is met. Each H100 also needs its own "
                       "power cable from the kit."
                   ),
                   standard=(
                       f"With six HPR Gold fans and the L-type heat sink and shroud the build "
                       f"is legal. {gok.reason}"
                   ),
                   expert=f"HPR Gold + L-type HSK: legal. Cable {gok.cable}.",
               ),
               ["fans", "cpu", *risers], GPU_LEGAL, 360),
        _state(7, "gpu-third", "A third double-width GPU: refused",
               L(
                   novice=(
                       "Try to add a third H100 and the count rule stops it: this server "
                       "takes two double-width GPUs at most, or up to eight thin ones."
                   ),
                   standard=f"A third H100 breaks the count rule: {g3.rule_text}",
                   expert="3 x DW: refused (max two).",
               ),
               ["riser1", "riser2", "riser3", "riser4"], GPU_THIRD, 390),
    ]
    return steps
