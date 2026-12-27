"""What can be ordered on the Pro Max Slim, and what each choice does to the
three ceilings. Processor, cooler, card and supply options carry the engine's
ids and names."""

from __future__ import annotations

from .engine import COOLERS, CPUS, GPUS, PSUS, REST_W, build_row, rail_cap_w
from .leveling import L
from .models import CatalogCategory, CatalogOption


def _cpu(cpu_id: str) -> CatalogOption:
    c = CPUS[cpu_id]
    turbo = "not found" if c.turbo_w is None else f"{c.turbo_w} W"
    row = build_row(cpu_id, "125" if c.base_w > 65 else "65", "rtx-pro-2000")
    if c.turbo_w is None:
        details = (
            f"Dell labels it {c.base_w} W. Intel's desktop brief does not list it, so the twin has no turbo "
            "figure and leaves its peak open."
        )
    elif row.peak_dc_watts > PSUS["psu-360"].rating_w:
        details = (
            f"{c.base_w} W base, {c.turbo_w} W turbo (Intel). With a 70 W card and the {REST_W} W estimate "
            f"the uncapped peak is {row.peak_dc_watts} W against 360 W, and one 18 A rail would hold it to "
            f"{rail_cap_w('one-rail'):g} W."
        )
    else:
        details = (
            f"{c.base_w} W base, {c.turbo_w} W turbo (Intel). With a 70 W card and the {REST_W} W estimate "
            f"the peak is {row.peak_dc_watts} W, inside 360 W and under one rail's cap."
        )
    return CatalogOption(id=c.id, name=c.name, summary=f"{c.base_w} W label, turbo {turbo}.", details=details)


def _gpu(gpu_id: str) -> CatalogOption:
    g = GPUS[gpu_id]
    return CatalogOption(
        id=g.id, name=g.name, summary=f"Half-height, {g.board_w} W, powered by the slot.",
        details=f"{g.board_w} W against the slot's 75 W. Board power from {g.source}.",
    )


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="graphics", name="Graphics (the slot's choice)",
        blurb=L(
            standard="Every option is a half-height card with no power cable.",
            novice="Only short graphics cards fit, and each takes all of its power from the slot.",
        ),
        limits="One x16 slot, 75 W.",
        region_ids=["gpu", "pcie-slot"],
        options=[_gpu(g) for g in GPUS],
    ),
    CatalogCategory(
        id="cooler", name="Processor cooler (the hours' choice)",
        blurb=L(
            standard="Two heatsinks for one socket; the choice sets the watts a long job gets.",
            novice="Two sizes of processor cooler. The bigger one lets the processor keep working harder.",
        ),
        limits="One per machine. Dell's pages do not say which processors may take the 65 W cooler.",
        region_ids=["cooler-125", "cooler-65"],
        options=[
            CatalogOption(id="65", name=COOLERS["65"].name, summary="The smaller heatsink.",
                          details="A 125 W processor on it settles near 65 W once the heatsink is warm."),
            CatalogOption(id="125", name=COOLERS["125"].name, summary="The larger heatsink, $70 more on the US page.",
                          details="Holds a 125 W processor at its base power for as long as the job runs."),
        ],
    ),
    CatalogCategory(
        id="power-supply", name="Power supply and its rails",
        blurb=L(
            standard="One supply; its 12 V output is divided into rails with their own limits.",
            novice="One power supply, which hands power out along separate lines that each have a limit.",
        ),
        limits="Fixed at purchase. The US configurator listed only the 360 W unit.",
        region_ids=["psu", "rail-12va", "rail-12vb", "rail-12vc"],
        options=[
            CatalogOption(id="psu-360", name=PSUS["psu-360"].name, summary="Rails 18 A, 18 A, 13 A.",
                          details="80 PLUS Platinum, 5 A maximum input, sold with or without a system fan."),
            CatalogOption(id="psu-260", name=PSUS["psu-260"].name, summary="Rails 18 A, 16 A.",
                          details="In the owner's manual (Rev. A00); not offered on the US page the spec read."),
        ],
    ),
    CatalogCategory(
        id="processor", name="Processor",
        blurb=L(
            standard="Intel Core Ultra 200S, 65 W and 125 W parts.",
            novice="Nine processors, from modest to very powerful.",
        ),
        limits="One socket.",
        region_ids=["cpu"],
        options=[_cpu(c) for c in CPUS],
    ),
    CatalogCategory(
        id="memory", name="Memory",
        blurb="Four DDR5 UDIMM slots.",
        limits="Up to 128 GB; speed falls with four modules.",
        region_ids=["ddr5"],
        options=[
            CatalogOption(id="mem-32", name="32 GB (2 × 16 GB, 5600 MT/s)", summary="Two modules.",
                          details="Runs at 5600 MT/s with one DIMM per channel (owner's manual)."),
            CatalogOption(id="mem-128", name="128 GB (4 × 32 GB, 4400 MT/s)", summary="All four slots.",
                          details="The largest configuration; four 32 GB modules run at 4400 MT/s."),
        ],
    ),
    CatalogCategory(
        id="storage", name="Storage",
        blurb="M.2 NVMe on the board, with SATA bays.",
        limits="The manual lists M.2 2280 and 2230 slots and SATA for a hard drive and an optical drive.",
        region_ids=["nvme", "board"],
        options=[
            CatalogOption(id="nvme-1tb", name="1 TB M.2 NVMe", summary="One solid-state drive.",
                          details="The boot and project drive of the builds here. Capacity is illustrative."),
        ],
    ),
]
