"""Three builds an R7615 is considered for, as data. Representative, not
Dell customer accounts; every outcome is read from the engine."""

from __future__ import annotations

from .engine import GPU_LEGAL, PAGE_DEFAULT, UPGRADE, judge
from .leveling import L
from .models import BuildRequest, Stat, UseCase, UseCaseItem
from .rules import Build

BUILDS: dict[str, Build] = {
    "page-default": PAGE_DEFAULT,
    "pay-for-6400": UPGRADE,
    "two-h100": GPU_LEGAL,
}


def _outcomes(case_id: str) -> list[Stat]:
    j = judge(BUILDS[case_id])
    out = [
        Stat(label="DIMMs", value=f"labelled {j.dimm_label_mts} MT/s, running at {j.dimm_run_mts} MT/s"),
        Stat(label="Peak memory bandwidth", value=f"{j.peak_bandwidth_gbs:g} GB/s (peak, not achieved)"),
        Stat(label="Per core", value=f"{j.per_core_gbs:g} GB/s on {j.cores} cores"),
    ]
    if j.bandwidth_lost_to_label_gbs:
        out.append(Stat(label="On the label only", value=f"{j.bandwidth_lost_to_label_gbs:g} GB/s never used"))
    out.append(Stat(label="GPU rules", value=j.reason))
    return out


USE_CASES: list[UseCase] = [
    UseCase(
        id="page-default",
        title="The page's default build",
        summary=L(
            novice="What Dell's web page builds before you change anything: one 16-core processor and twelve 5600 MT/s memory sticks that run at 4800.",
            standard="EPYC 9124 with twelve 64 GB 5600 MT/s RDIMMs: 768 GB at 4800 MT/s, 460.8 GB/s peak.",
            expert="9124 + 12 x 64 GB 5600 -> 4800, 460.8 GB/s.",
        ),
        narrative=[
            L(
                novice="A small company wants one general server for databases and virtual machines, and takes the page's default.",
                standard="A general-purpose virtualisation host on the configurator's default build.",
                expert="Default VM host.",
            ),
            L(
                novice="Its memory sticks say 5600, and they run at 4800, because the processor cannot drive them faster.",
                standard="The 5600 MT/s DIMMs run at 4800 MT/s: the 4th-gen EPYC's ceiling at one DIMM per channel.",
                expert="5600 trains at 4800.",
            ),
        ],
        config=[
            UseCaseItem(category_id="processor", option_id="9124", qty=1, rationale="The default 16-core part."),
            UseCaseItem(category_id="memory", option_id="dimm-5600", qty=12, rationale="One per channel."),
            UseCaseItem(category_id="chassis", option_id="16x25", qty=1, rationale="The default chassis."),
        ],
        outcomes=_outcomes("page-default"),
        build=BuildRequest(**BUILDS["page-default"]._asdict()),
    ),
    UseCase(
        id="pay-for-6400",
        title="Paying for 6400 MT/s memory",
        summary=L(
            novice="A buyer picks the faster 6400 MT/s memory sticks and gets exactly the same speed as before.",
            standard="6400 MT/s DIMMs run at 4800: the same 460.8 GB/s, with 153.6 GB/s of the label never used.",
            expert="6400 -> 4800; 153.6 GB/s unused.",
        ),
        narrative=[
            L(
                novice="An analytics team reads that faster memory helps their queries and picks 6400 MT/s sticks.",
                standard="An analytics team wants more memory bandwidth and picks the 6400 MT/s DIMMs.",
                expert="Bandwidth-bound analytics.",
            ),
            L(
                novice="The processor runs them at 4800, like the 5600 ones. To get more bandwidth they would need a processor that drives memory faster, not faster sticks.",
                standard="The 4th-gen EPYC runs them at 4800 MT/s. The 5th-generation servers in this repo (R6715, R7725) run 6400 MT/s DIMMs at 6400; this one cannot.",
                expert="Processor-bound at 4800; label irrelevant.",
            ),
        ],
        config=[
            UseCaseItem(category_id="memory", option_id="dimm-6400", qty=12, rationale="The faster label."),
            UseCaseItem(category_id="processor", option_id="9124", qty=1, rationale="Unchanged."),
        ],
        outcomes=_outcomes("pay-for-6400"),
        build=BuildRequest(**BUILDS["pay-for-6400"]._asdict()),
    ),
    UseCase(
        id="two-h100",
        title="Two H100s for inference",
        summary=L(
            novice="Two big graphics cards fit only after the chassis, the fans and the heat sink are all changed to what Dell's rules ask.",
            standard="Two double-width H100s: 16 x 2.5-inch chassis, riser RC 3-2, six HPR Gold fans, L-type heat sink and shroud, one 2 x 6 + 1 x 4 cable each.",
            expert="2 x H100: 16 x 2.5, RC3-2, HPR Gold, L-type.",
        ),
        narrative=[
            L(
                novice="A team wants to run AI models on two NVIDIA H100 cards in this server.",
                standard="An inference team wants two H100s in one R7615.",
                expert="2 x H100 inference.",
            ),
            L(
                novice="Dell's rules say no to the large-disk chassis, then no to the default fans, then yes once the HPR Gold fans and the L-shaped heat sink are fitted. A third card would be one too many.",
                standard="The GPU kit refuses the 12 x 3.5-inch chassis, then the default fans; with HPR Gold fans and L-type heat sinks the build is legal. A third double-width card breaks the two-card limit.",
                expert="Chassis, fans, heat sink; then legal; third DW refused.",
            ),
        ],
        config=[
            UseCaseItem(category_id="gpu", option_id="h100", qty=2, rationale="Double width, R1P and R4P."),
            UseCaseItem(category_id="gpu", option_id="hpr-gold", qty=6, rationale="The kit's fans."),
            UseCaseItem(category_id="gpu", option_id="l-type", qty=1, rationale="Every GPU build."),
            UseCaseItem(category_id="chassis", option_id="rc3-2", qty=1, rationale="Two DW positions."),
        ],
        outcomes=_outcomes("two-h100"),
        build=BuildRequest(**BUILDS["two-h100"]._asdict()),
    ),
]
