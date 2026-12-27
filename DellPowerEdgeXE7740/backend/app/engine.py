"""Pure power-budget engine for the PowerEdge XE7740.

``simulate()`` returns the deterministic trace of one walk: the GPU cage is
filled with eight double-wide cards, the server is powered and loaded, the
line voltage drops, a supply fails, and then the same box is refitted with
sixteen single-wide cards and the same three things happen again. Same purity
rule as every other twin in this repo: no FastAPI, no IO, no timers.

Every constant below is a figure from Dell's PowerEdge XE7740 Installation
and Service Manual (read 2026-12-05; URLs in ``sources.json``), and every
number in a trace step is one of them or arithmetic on them. Three things
are this twin's own and are labelled so wherever they are shown:

* the budget is a sum of nameplate figures. Dell's manual publishes a
  supported / not supported matrix, not the formula iDRAC uses;
* which supply bays sit on grid A and which on grid B. Dell gives the split
  (one and one in the CPU zone, three and three in the GPU zone), not the bays;
* the two line voltages, 230 V and 208 V, chosen inside Dell's two ranges.

The CPU zone's ledger is deliberately incomplete: Dell publishes the
processors' thermal design power and nothing for the DIMMs, drives, mid-tray
fans or boards, so only the processors are counted there.
"""

from __future__ import annotations

from typing import NamedTuple

from .airflow import estimate
from .leveling import L
from .models import PowerOnState

# --- Dell's figures (PowerEdge XE7740 Installation and Service Manual) -------

#: "GPU Specifications": eight DW-FHFL slots up to 600 W or sixteen SW-FHFL
#: slots up to 75 W.
DW_CARDS = 8
DW_CAP_WATTS = 600
SW_CARDS = 16
SW_CAP_WATTS = 75

#: "Expansion card specifications": GPU slots 21 to 36, all x16; the odd ones
#: take a double-wide or a single-wide card, the even ones single-wide only.
#: Every slot's own power is 75 W.
GPU_SLOTS = tuple(range(21, 37))
DW_SLOTS = tuple(n for n in GPU_SLOTS if n % 2 == 1)
SLOT_WATTS = 75

#: "PSU specifications": the 3200 W Titanium supply delivers 3200 W on
#: 220.1 to 240 V AC and 2900 W on 200 to 220 V AC.
PSU_HIGH_LINE_WATTS = 3200
PSU_LOW_LINE_WATTS = 2900
HIGH_LINE_VOLTS = (220, 240)   # above 220, up to 240
LOW_LINE_VOLTS = (200, 220)    # 200 up to and including 220

#: "PSU specifications": eight supplies, two in the CPU zone (PSU 1 and 2)
#: and six in the GPU zone (PSU 3 to 8). Full redundancy is N+N per zone:
#: 1+1 and 3+3.
CPU_ZONE_PSUS = ("psu-1", "psu-2")
GPU_ZONE_PSUS = ("psu-3", "psu-4", "psu-5", "psu-6", "psu-7", "psu-8")
ALL_PSUS = CPU_ZONE_PSUS + GPU_ZONE_PSUS

#: ILLUSTRATIVE: Dell gives the split per zone, not the bays on each grid.
GRID_A = ("psu-1", "psu-3", "psu-5", "psu-7")
GRID_B = ("psu-2", "psu-4", "psu-6", "psu-8")

#: "PSU-GPU Configuration Matrix", table "Total Power Consumption - Other
#: Components": 12 GPU fans 2160, 1 baseboard 200, 8 NICs 1000. The table
#: prints no unit; the figures are read as watts.
GPU_FAN_COUNT = 12
GPU_FAN_WATTS = 2160
BASEBOARD_WATTS = 200
NIC_COUNT = 8
NIC_WATTS = 1000

#: "Thermal restriction matrix": Xeon 6787P, 86 cores, 350 W.
CPU_COUNT = 2
CPU_TDP_WATTS = 350

#: "Thermal restriction matrix": maximum ambient with the cage full.
#: H200 NVL 30 C, L4 35 C; processors and memory 35 C.
MAX_INLET_C = {"empty": 35, "dw": 30, "sw": 35}

#: ILLUSTRATIVE scenario inputs, inside Dell's two voltage ranges.
LINE_HIGH = 230
LINE_LOW = 208

#: "PSU-GPU Configuration Matrix", redundancy policies.
POLICIES = ("not-redundant", "psu-redundant", "ab-grid")


class PopulationSpec(NamedTuple):
    id: str
    cards: int
    slots_per_card: int
    cap_watts: int
    example_card: str
    slots: tuple[int, ...]


POPULATIONS = {
    "dw": PopulationSpec("dw", DW_CARDS, 2, DW_CAP_WATTS, "NVIDIA H200 NVL", DW_SLOTS),
    "sw": PopulationSpec("sw", SW_CARDS, 1, SW_CAP_WATTS, "NVIDIA L4", GPU_SLOTS),
}


class Budget(NamedTuple):
    """The ledger of one configuration at one moment. All watts."""

    psu_watts: int
    derating_per_psu_watts: int
    psus_live: int
    installed_capacity_watts: int
    capacity_lost_to_line_watts: int
    accel_watts: int
    gpu_zone_load_watts: int
    gpu_zone_psus_live: int
    gpu_zone_capacity_watts: int
    gpu_zone_grid_a_watts: int
    gpu_zone_grid_b_watts: int
    gpu_zone_guaranteed_watts: int
    gpu_zone_headroom_watts: int
    grid_redundant: bool
    gpu_zone_psus_needed: int
    cpu_watts: int
    cpu_zone_guaranteed_watts: int


def psu_rating_watts(line_volts: float) -> int:
    """Dell's rule for the 3200 W supply: 3200 W above 220 V and up to 240 V,
    2900 W from 200 V to 220 V. Outside both ranges this supply is not rated."""
    if HIGH_LINE_VOLTS[0] < line_volts <= HIGH_LINE_VOLTS[1]:
        return PSU_HIGH_LINE_WATTS
    if LOW_LINE_VOLTS[0] <= line_volts <= LOW_LINE_VOLTS[1]:
        return PSU_LOW_LINE_WATTS
    raise ValueError(f"the 3200 W supply is not rated at {line_volts} V")


def accel_watts(population: str, cards: int, card_watts: int | None = None) -> int:
    """Budgeted accelerator power: cards times watts per card, refused if it
    breaks Dell's count or per-card limit for the population."""
    spec = POPULATIONS[population]
    watts = spec.cap_watts if card_watts is None else card_watts
    if not 0 <= cards <= spec.cards:
        raise ValueError(f"{population}: {cards} cards, the cage takes {spec.cards}")
    if not 0 <= watts <= spec.cap_watts:
        raise ValueError(f"{population}: {watts} W per card, the limit is {spec.cap_watts}")
    return cards * watts


def gpu_zone_load_watts(accel: int) -> int:
    """The GPU zone's budget: the cards plus Dell's three other components."""
    return accel + GPU_FAN_WATTS + BASEBOARD_WATTS + NIC_WATTS


def guaranteed_watts(policy: str, live_a: int, live_b: int, psu_watts: int) -> int:
    """What a zone can still deliver after the loss its policy is meant to
    survive: nothing more for Not Redundant, one supply for PSU Redundant,
    a whole grid (the larger one, so the smaller is what remains) for A/B Grid."""
    if policy == "not-redundant":
        return (live_a + live_b) * psu_watts
    if policy == "psu-redundant":
        return max(live_a + live_b - 1, 0) * psu_watts
    if policy == "ab-grid":
        return min(live_a, live_b) * psu_watts
    raise ValueError(f"unknown redundancy policy {policy!r}")


def psus_needed(load_watts: int, psu_watts: int) -> int:
    """The fewest supplies whose ratings add up to the load."""
    return -(-load_watts // psu_watts)


def budget(
    population: str,
    cards: int,
    line_volts: float,
    failed: tuple[str, ...] = (),
    policy: str = "ab-grid",
    card_watts: int | None = None,
) -> Budget:
    """The whole ledger for one configuration. ``failed`` names supply bays."""
    unknown = [p for p in failed if p not in ALL_PSUS]
    if unknown or len(set(failed)) != len(failed):
        raise ValueError(f"bad failed supplies {failed!r}")
    rating = psu_rating_watts(line_volts)
    lost_each = PSU_HIGH_LINE_WATTS - rating
    live = [p for p in ALL_PSUS if p not in failed]
    gpu_a = sum(1 for p in live if p in GPU_ZONE_PSUS and p in GRID_A)
    gpu_b = sum(1 for p in live if p in GPU_ZONE_PSUS and p in GRID_B)
    cpu_a = sum(1 for p in live if p in CPU_ZONE_PSUS and p in GRID_A)
    cpu_b = sum(1 for p in live if p in CPU_ZONE_PSUS and p in GRID_B)
    accel = accel_watts(population, cards, card_watts)
    load = gpu_zone_load_watts(accel)
    guaranteed = guaranteed_watts(policy, gpu_a, gpu_b, rating)
    return Budget(
        psu_watts=rating,
        derating_per_psu_watts=lost_each,
        psus_live=len(live),
        installed_capacity_watts=len(live) * rating,
        capacity_lost_to_line_watts=len(live) * lost_each,
        accel_watts=accel,
        gpu_zone_load_watts=load,
        gpu_zone_psus_live=gpu_a + gpu_b,
        gpu_zone_capacity_watts=(gpu_a + gpu_b) * rating,
        gpu_zone_grid_a_watts=gpu_a * rating,
        gpu_zone_grid_b_watts=gpu_b * rating,
        gpu_zone_guaranteed_watts=guaranteed,
        gpu_zone_headroom_watts=guaranteed - load,
        grid_redundant=guaranteed >= load,
        gpu_zone_psus_needed=psus_needed(load, rating),
        cpu_watts=CPU_COUNT * CPU_TDP_WATTS,
        cpu_zone_guaranteed_watts=guaranteed_watts(policy, cpu_a, cpu_b, rating),
    )


# --- the trace ----------------------------------------------------------------

FAILED_PSU = "psu-3"


def _slots(population: str) -> list[str]:
    return [f"slot-{n}" for n in POPULATIONS[population].slots]


def _w(watts: int) -> str:
    return f"{watts:,} W"


def _state(
    step: int,
    phase: str,
    label: str,
    description: str,
    active: list[str],
    *,
    population: str,
    cards: int,
    line_volts: int,
    powered: bool,
    failed: tuple[str, ...] = (),
    cycle_cost: int = 1,
) -> PowerOnState:
    b = budget(population, cards, line_volts, failed)
    spec = POPULATIONS[population]
    inlet = MAX_INLET_C[population if cards else "empty"]
    fan = estimate(b.accel_watts, inlet)  # beside the nameplate ledger (DCI-244)
    load_estimate = None if fan.zone_load_watts is None else round(fan.zone_load_watts)
    return PowerOnState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=[r for r in active if r not in failed],
        failed_regions=list(failed),
        cycle_cost=cycle_cost,
        population=population,
        cards=cards,
        card_cap_watts=spec.cap_watts,
        slots_covered=cards * spec.slots_per_card,
        max_inlet_c=inlet,
        powered=powered,
        line_volts=line_volts,
        gpu_fan_watts=GPU_FAN_WATTS,
        baseboard_watts=BASEBOARD_WATTS,
        nic_watts=NIC_WATTS,
        gpu_fan_watts_estimate=None if fan.fan_watts is None else round(fan.fan_watts),
        gpu_zone_load_estimate_watts=load_estimate,
        gpu_zone_headroom_estimate_watts=(
            None if load_estimate is None else b.gpu_zone_guaranteed_watts - load_estimate
        ),
        **b._asdict(),
    )


def simulate() -> list[PowerOnState]:
    """The budget walk through both populations, as pure data."""
    psus = list(ALL_PSUS)
    gpu_psus = list(GPU_ZONE_PSUS)
    dw, sw = _slots("dw"), _slots("sw")

    empty = budget("dw", 0, LINE_HIGH)
    dw_hi = budget("dw", DW_CARDS, LINE_HIGH)
    dw_lo = budget("dw", DW_CARDS, LINE_LOW)
    dw_fail = budget("dw", DW_CARDS, LINE_LOW, (FAILED_PSU,))
    sw_hi = budget("sw", SW_CARDS, LINE_HIGH)
    sw_lo = budget("sw", SW_CARDS, LINE_LOW)
    sw_fail = budget("sw", SW_CARDS, LINE_LOW, (FAILED_PSU,))
    overhead = GPU_FAN_WATTS + BASEBOARD_WATTS + NIC_WATTS
    ratio = dw_hi.accel_watts // sw_hi.accel_watts
    cable_watts = DW_CAP_WATTS - SLOT_WATTS

    return [
        _state(
            0, "empty", "Racked, with the GPU cage empty",
            L(
                novice=(
                    "The server is in its rack, switched off, with no accelerator "
                    "cards fitted yet. It is four rack units tall and built as two "
                    "layers. The thin top layer holds the two processors and the "
                    "memory. The thick bottom layer is a cage with sixteen card "
                    "slots in a row. Eight power supplies are fitted at the back, "
                    "two for the top layer and six for the bottom one. Before any "
                    f"card goes in, the bottom layer already has {_w(overhead)} "
                    "set aside in Dell's own table for its twelve fans, its board "
                    "and its eight network cards. A watt is the unit of power, and "
                    "a budget here means power that must be available, not power "
                    "being used right now."
                ),
                standard=(
                    "The XE7740 is racked and dark, its GPU cage empty. The 4U "
                    "chassis is two zones stacked: a 1U CPU zone on top with two "
                    "Xeon 6 processors and 32 DIMM slots, and a 3U GPU zone below "
                    "with sixteen PCIe slots, numbered 21 to 36. Eight power "
                    "supplies are fitted, two feeding the CPU zone and six feeding "
                    "the GPU zone. Dell's manual already budgets "
                    f"{_w(overhead)} in the GPU zone for things that are not "
                    f"accelerators: {_w(GPU_FAN_WATTS)} for twelve front fans, "
                    f"{_w(BASEBOARD_WATTS)} for the baseboard and "
                    f"{_w(NIC_WATTS)} for eight network cards."
                ),
                expert=(
                    "Racked, dark, cage empty. 1U CPU zone (2 x Xeon 6, 32 DIMMs, "
                    "PSU 1 and 2) over a 3U GPU zone (slots 21 to 36, PSU 3 to 8). "
                    f"GPU-zone overhead per Dell: {_w(overhead)} "
                    "(12 fans, baseboard, 8 NICs)."
                ),
            ),
            [],
            population="dw", cards=0, line_volts=LINE_HIGH, powered=False,
        ),
        _state(
            1, "populate", "Eight double-wide cards go in",
            L(
                novice=(
                    "Eight accelerator cards are fitted. These are the "
                    "double-wide kind: each is as thick as two slots, so it plugs "
                    "into an odd-numbered slot and covers the even-numbered slot "
                    "beside it. Eight cards therefore use up all sixteen "
                    "positions. Dell allows a card of this kind to use up to "
                    f"{DW_CAP_WATTS} watts. The slot it plugs into supplies only "
                    f"{SLOT_WATTS} watts, so the other {cable_watts} watts have "
                    "to reach the card some other way. Eight cards at "
                    f"{DW_CAP_WATTS} watts is {_w(dw_hi.accel_watts)}. Added to "
                    f"the fans, board and network cards, the bottom layer now "
                    f"has a budget of {_w(dw_hi.gpu_zone_load_watts)}."
                ),
                standard=(
                    "Eight double-wide, full-height, full-length cards go into "
                    "the odd-numbered slots, 21 to 35. Each covers its "
                    "even-numbered neighbour, so eight cards take all sixteen "
                    f"positions. Dell's limit is {DW_CAP_WATTS} W per double-wide "
                    f"card. Each slot supplies {SLOT_WATTS} W, so up to "
                    f"{cable_watts} W per card arrives outside the slot. The "
                    f"accelerator budget is 8 x {DW_CAP_WATTS} = "
                    f"{_w(dw_hi.accel_watts)}, and the GPU zone's budget becomes "
                    f"{_w(dw_hi.gpu_zone_load_watts)}. The trace fits NVIDIA "
                    "H200 NVL cards, one of the 600 W cards Dell's manual lists."
                ),
                expert=(
                    f"8 x DW-FHFL in slots 21 to 35 (odd), {DW_CAP_WATTS} W cap "
                    f"each, {SLOT_WATTS} W of it through the slot. Accelerators "
                    f"{_w(dw_hi.accel_watts)}; GPU zone {_w(dw_hi.gpu_zone_load_watts)}."
                ),
            ),
            dw,
            population="dw", cards=DW_CARDS, line_volts=LINE_HIGH, powered=False,
        ),
        _state(
            2, "poweron", f"Power on at {LINE_HIGH} V: two zones, eight supplies",
            L(
                novice=(
                    f"Power is connected at {LINE_HIGH} volts and the supplies "
                    "switch on. At this voltage each supply delivers "
                    f"{_w(dw_hi.psu_watts)}, so eight of them could deliver "
                    f"{_w(dw_hi.installed_capacity_watts)} in all. But the "
                    "supplies are not one pool. Two feed the top layer and six "
                    "feed the bottom layer, and Dell says the server needs at "
                    "least one working supply in each group before it will start. "
                    "The six for the bottom layer are split across two separate "
                    "power feeds, three on each. That way a whole feed can go "
                    "dark and three supplies remain. Three supplies give "
                    f"{_w(dw_hi.gpu_zone_guaranteed_watts)}. The budget is "
                    f"{_w(dw_hi.gpu_zone_load_watts)}, so "
                    f"{_w(dw_hi.gpu_zone_headroom_watts)} is spare."
                ),
                standard=(
                    f"The supplies energize at {LINE_HIGH} V, where each is rated "
                    f"{_w(dw_hi.psu_watts)}: {_w(dw_hi.installed_capacity_watts)} "
                    "installed. Dell's manual splits them into two zones and "
                    "requires at least one live supply in each for standby power; "
                    "with none in the GPU zone the system stays on hold. Full "
                    "redundancy is N+N per zone, 1+1 for the CPU zone and 3+3 for "
                    "the GPU zone, each half on its own grid. So the number that "
                    "matters is what three GPU-zone supplies deliver: "
                    f"{_w(dw_hi.gpu_zone_guaranteed_watts)}. Against a budget of "
                    f"{_w(dw_hi.gpu_zone_load_watts)} that leaves "
                    f"{_w(dw_hi.gpu_zone_headroom_watts)} of headroom. The sum is "
                    "this twin's arithmetic on Dell's figures. Dell publishes "
                    "which configurations are supported, not iDRAC's formula."
                ),
                expert=(
                    f"{LINE_HIGH} V: {_w(dw_hi.psu_watts)} per supply, "
                    f"{_w(dw_hi.installed_capacity_watts)} installed. A/B grid, "
                    "1+1 CPU zone and 3+3 GPU zone. GPU zone guaranteed "
                    f"{_w(dw_hi.gpu_zone_guaranteed_watts)} against "
                    f"{_w(dw_hi.gpu_zone_load_watts)}: headroom "
                    f"{_w(dw_hi.gpu_zone_headroom_watts)}."
                ),
            ),
            psus + ["dc-scm"],
            population="dw", cards=DW_CARDS, line_volts=LINE_HIGH, powered=True,
        ),
        _state(
            3, "load", "Full load, and every watt leaves in air",
            L(
                novice=(
                    "The cards are put to work at their full allowance. Nearly "
                    "all the electricity a computer takes in comes out as heat, "
                    "and this server has no water pipes: fans carry all of it "
                    "away. Twelve fans across the front push air through the card "
                    "cage, and four pairs of fans further back cool the "
                    "processors and memory in the top layer. Dell sets a limit on "
                    "how warm the room air entering the server may be. With eight "
                    "H200 NVL cards fitted, that limit is "
                    f"{MAX_INLET_C['dw']} degrees Celsius. With the cage empty it "
                    f"was {MAX_INLET_C['empty']}. The power figures have not "
                    "changed from the last step. They were always the full-load "
                    "budget."
                ),
                standard=(
                    "The cards run at their caps. The server is air-cooled "
                    "throughout: twelve high-performance fans across the front "
                    "of the GPU zone, and four dual-fan modules in the mid tray "
                    f"of the CPU zone. The {_w(GPU_FAN_WATTS)} Dell budgets for "
                    "the twelve GPU fans is nearly two thirds of the zone's "
                    "non-accelerator budget. Dell's thermal table caps the inlet "
                    f"air at {MAX_INLET_C['dw']} C with eight H200 NVL cards, "
                    f"down from {MAX_INLET_C['empty']} C for the processors and "
                    "memory alone. The ledger is unchanged from power-on, because "
                    "it was a full-load budget from the start. Above it, the CPU "
                    f"zone carries two processors of {CPU_TDP_WATTS} W thermal "
                    "design power; Dell publishes no figure for the rest of that "
                    "zone, so the twin does not total it."
                ),
                expert=(
                    f"Cards at cap. 12 front GPU fans ({_w(GPU_FAN_WATTS)} "
                    "budgeted) plus 4 mid-tray dual-fan modules; no liquid. Inlet "
                    f"limit {MAX_INLET_C['dw']} C with 8 x H200 NVL. Ledger "
                    f"unchanged. CPU zone: 2 x {CPU_TDP_WATTS} W TDP, remainder "
                    "unpublished."
                ),
            ),
            dw + ["gpu-fans", "mid-fans", "cpu-0", "cpu-1", "dimms-0", "dimms-1"],
            population="dw", cards=DW_CARDS, line_volts=LINE_HIGH, powered=True,
        ),
        _state(
            4, "derate", f"The line drops to {LINE_LOW} V: 300 W less from every supply",
            L(
                novice=(
                    f"Now suppose the building delivers {LINE_LOW} volts and not "
                    f"{LINE_HIGH}. Nothing is broken. But Dell rates this power "
                    f"supply at {_w(dw_hi.psu_watts)} only above 220 volts. From "
                    f"200 to 220 volts the same supply is rated "
                    f"{_w(dw_lo.psu_watts)}. That is "
                    f"{dw_lo.derating_per_psu_watts} watts less from each of the "
                    f"eight supplies, {_w(dw_lo.capacity_lost_to_line_watts)} "
                    "less in all, and not one part has failed. For the bottom "
                    "layer, three supplies now give "
                    f"{_w(dw_lo.gpu_zone_guaranteed_watts)}. The budget is still "
                    f"{_w(dw_lo.gpu_zone_load_watts)}, so the spare power has "
                    f"shrunk from {_w(dw_hi.gpu_zone_headroom_watts)} to "
                    f"{_w(dw_lo.gpu_zone_headroom_watts)}."
                ),
                standard=(
                    f"The line voltage falls from {LINE_HIGH} V to {LINE_LOW} V. "
                    "Dell rates the 3200 W supply at "
                    f"{_w(dw_hi.psu_watts)} on 220.1 to 240 V and at "
                    f"{_w(dw_lo.psu_watts)} on 200 to 220 V, so each live supply "
                    f"loses exactly {dw_lo.derating_per_psu_watts} W. Eight "
                    f"supplies lose {_w(dw_lo.capacity_lost_to_line_watts)} of "
                    "installed capacity, 9.4% of it, without a single failure. "
                    "The GPU zone's guaranteed power falls from "
                    f"{_w(dw_hi.gpu_zone_guaranteed_watts)} to "
                    f"{_w(dw_lo.gpu_zone_guaranteed_watts)} and its headroom from "
                    f"{_w(dw_hi.gpu_zone_headroom_watts)} to "
                    f"{_w(dw_lo.gpu_zone_headroom_watts)}. The budget still "
                    "closes, with much less to spare."
                ),
                expert=(
                    f"{LINE_LOW} V: rating {_w(dw_lo.psu_watts)}, "
                    f"-{dw_lo.derating_per_psu_watts} W per live supply, "
                    f"-{_w(dw_lo.capacity_lost_to_line_watts)} installed (9.4%), "
                    "no failure. GPU zone guaranteed "
                    f"{_w(dw_lo.gpu_zone_guaranteed_watts)}; headroom "
                    f"{_w(dw_lo.gpu_zone_headroom_watts)}."
                ),
            ),
            psus,
            population="dw", cards=DW_CARDS, line_volts=LINE_LOW, powered=True,
        ),
        _state(
            5, "psufail", "One GPU-zone supply fails",
            L(
                novice=(
                    "One of the six supplies for the bottom layer fails. The "
                    "server keeps running: the five that are left can deliver "
                    f"{_w(dw_fail.gpu_zone_capacity_watts)}, far more than the "
                    f"{_w(dw_fail.gpu_zone_load_watts)} budget. What has been "
                    "lost is the safety margin. One power feed now has only two "
                    "working supplies behind it. If the other feed went dark, "
                    "those two would have to carry everything, and two supplies "
                    f"give {_w(dw_fail.gpu_zone_guaranteed_watts)}. That is "
                    f"{_w(-dw_fail.gpu_zone_headroom_watts)} short. Dell's manual "
                    "lists a GPU power brake for this arrangement, a signal that "
                    "makes accelerator cards cut their power. It does not say by "
                    "how much. This twin places the failed supply on feed A as an "
                    "illustration; Dell does not say which bays share a feed."
                ),
                standard=(
                    "PSU 3 fails. Five GPU-zone supplies remain, "
                    f"{_w(dw_fail.gpu_zone_capacity_watts)} at this voltage, so "
                    f"the {_w(dw_fail.gpu_zone_load_watts)} budget is still "
                    "carried. Redundancy is what went. One grid now has two "
                    "supplies behind it, and the zone needs "
                    f"{dw_fail.gpu_zone_psus_needed}. If the other grid dropped, "
                    f"two supplies would offer {_w(dw_fail.gpu_zone_guaranteed_watts)}: "
                    f"headroom is {_w(dw_fail.gpu_zone_headroom_watts)}. Dell's "
                    "manual lists a GPU power brake as supported under the A/B "
                    "Grid policy; it does not publish how far the brake "
                    "throttles. Which bay sits on which grid is illustrative."
                ),
                expert=(
                    "PSU 3 down. GPU zone 5 live, "
                    f"{_w(dw_fail.gpu_zone_capacity_watts)}: load carried. Grid "
                    f"redundancy lost: smaller grid 2 x {_w(dw_fail.psu_watts)} = "
                    f"{_w(dw_fail.gpu_zone_guaranteed_watts)}, headroom "
                    f"{_w(dw_fail.gpu_zone_headroom_watts)}. Dell lists a GPU "
                    "power brake here; throttle depth unpublished."
                ),
            ),
            gpu_psus + dw,
            population="dw", cards=DW_CARDS, line_volts=LINE_LOW, powered=True,
            failed=(FAILED_PSU,), cycle_cost=2,
        ),
        _state(
            6, "swap", "Sixteen single-wide cards replace the eight",
            L(
                novice=(
                    "The server is shut down. The failed supply is replaced, and "
                    "the eight thick cards come out. In their place go sixteen "
                    "thin cards, one in every slot, odd and even. The box, its "
                    "fans and its power supplies are the same ones. Dell allows a "
                    f"card of this thin kind only {SW_CAP_WATTS} watts, which is "
                    "exactly what a slot supplies by itself. Sixteen cards at "
                    f"{SW_CAP_WATTS} watts is {_w(sw_hi.accel_watts)}. The eight "
                    f"thick cards were budgeted {_w(dw_hi.accel_watts)}. So there "
                    "are twice as many cards, and they are allowed one quarter "
                    "of the power. The bottom layer's whole budget falls from "
                    f"{_w(dw_hi.gpu_zone_load_watts)} to "
                    f"{_w(sw_hi.gpu_zone_load_watts)}. The trace fits NVIDIA L4 "
                    "cards, the single-wide card in Dell's manual."
                ),
                standard=(
                    "The server is powered down, PSU 3 is replaced, and the cage "
                    "is refitted: eight double-wide cards out, sixteen "
                    "single-wide cards in, one in every slot from 21 to 36. "
                    f"Dell's limit for a single-wide card is {SW_CAP_WATTS} W, "
                    "the power a slot supplies by itself. The accelerator budget "
                    f"is 16 x {SW_CAP_WATTS} = {_w(sw_hi.accel_watts)}, against "
                    f"{_w(dw_hi.accel_watts)} before: twice the cards, one "
                    f"quarter of the watts, a {ratio} to 1 range in one chassis. "
                    "The fans, baseboard and network cards keep their budget, so "
                    f"the GPU zone falls from {_w(dw_hi.gpu_zone_load_watts)} to "
                    f"{_w(sw_hi.gpu_zone_load_watts)}. The trace fits NVIDIA L4 "
                    "cards (72 W each, under the cap)."
                ),
                expert=(
                    f"Down, PSU 3 replaced, cage refitted: 16 x SW-FHFL at "
                    f"{SW_CAP_WATTS} W cap, slots 21 to 36. Accelerators "
                    f"{_w(sw_hi.accel_watts)} against {_w(dw_hi.accel_watts)}: "
                    f"{ratio} to 1. GPU zone {_w(sw_hi.gpu_zone_load_watts)}."
                ),
            ),
            sw,
            population="sw", cards=SW_CARDS, line_volts=LINE_HIGH, powered=False,
            cycle_cost=4,
        ),
        _state(
            7, "reload", f"The same box at {LINE_HIGH} V and full load",
            L(
                novice=(
                    f"Power comes back at {LINE_HIGH} volts and the sixteen cards "
                    "are put to work. The supplies are the same eight, so three "
                    f"of them still give {_w(sw_hi.gpu_zone_guaranteed_watts)}. "
                    f"The budget is now {_w(sw_hi.gpu_zone_load_watts)}, so "
                    f"{_w(sw_hi.gpu_zone_headroom_watts)} is spare, where the "
                    f"thick cards left {_w(dw_hi.gpu_zone_headroom_watts)}. The "
                    "air limit moves too. With sixteen L4 cards Dell allows room "
                    f"air of up to {MAX_INLET_C['sw']} degrees Celsius, five "
                    "degrees warmer than with the eight H200 NVL cards. The twin "
                    "keeps the fans at the same budget as before, because Dell's "
                    "table gives one fan figure and does not lower it for "
                    "smaller cards."
                ),
                standard=(
                    f"The same chassis comes back up at {LINE_HIGH} V and runs "
                    "its sixteen cards at their caps. Three GPU-zone supplies "
                    f"still guarantee {_w(sw_hi.gpu_zone_guaranteed_watts)}; "
                    f"against {_w(sw_hi.gpu_zone_load_watts)} the headroom is "
                    f"{_w(sw_hi.gpu_zone_headroom_watts)}, where the double-wide "
                    f"population left {_w(dw_hi.gpu_zone_headroom_watts)}. The "
                    f"zone's budget now fits inside {sw_hi.gpu_zone_psus_needed} "
                    f"supplies, not {dw_hi.gpu_zone_psus_needed}. Dell's inlet "
                    f"limit rises to {MAX_INLET_C['sw']} C with sixteen L4 "
                    "cards. The fan budget is held at Dell's one published "
                    "figure; the manual does not give a lower one for this "
                    "population."
                ),
                expert=(
                    f"{LINE_HIGH} V, 16 cards at cap. Guaranteed "
                    f"{_w(sw_hi.gpu_zone_guaranteed_watts)} against "
                    f"{_w(sw_hi.gpu_zone_load_watts)}: headroom "
                    f"{_w(sw_hi.gpu_zone_headroom_watts)}; "
                    f"{sw_hi.gpu_zone_psus_needed} supplies carry the zone. "
                    f"Inlet limit {MAX_INLET_C['sw']} C."
                ),
            ),
            psus + sw + ["gpu-fans", "mid-fans", "cpu-0", "cpu-1", "dimms-0", "dimms-1", "dc-scm"],
            population="sw", cards=SW_CARDS, line_volts=LINE_HIGH, powered=True,
        ),
        _state(
            8, "rederate", f"The same drop to {LINE_LOW} V",
            L(
                novice=(
                    f"The building voltage drops to {LINE_LOW} volts again. The "
                    "supplies do not know what cards are fitted, so the loss is "
                    f"the same as before: {sw_lo.derating_per_psu_watts} watts "
                    f"from each one, {_w(sw_lo.capacity_lost_to_line_watts)} in "
                    "all. Three supplies for the bottom layer now give "
                    f"{_w(sw_lo.gpu_zone_guaranteed_watts)}. With the thin cards "
                    f"that still leaves {_w(sw_lo.gpu_zone_headroom_watts)} "
                    "spare. With the thick cards the same drop left "
                    f"{_w(dw_lo.gpu_zone_headroom_watts)}."
                ),
                standard=(
                    f"The line falls to {LINE_LOW} V again, and the supplies "
                    f"lose the same {sw_lo.derating_per_psu_watts} W each, "
                    f"{_w(sw_lo.capacity_lost_to_line_watts)} in all: the "
                    "derating belongs to the supply and the voltage, not to the "
                    "cards. The GPU zone's guaranteed power is "
                    f"{_w(sw_lo.gpu_zone_guaranteed_watts)} and its headroom "
                    f"{_w(sw_lo.gpu_zone_headroom_watts)}, where the double-wide "
                    f"population had {_w(dw_lo.gpu_zone_headroom_watts)} at this "
                    "point."
                ),
                expert=(
                    f"{LINE_LOW} V: same -{sw_lo.derating_per_psu_watts} W per "
                    f"supply, -{_w(sw_lo.capacity_lost_to_line_watts)}. Headroom "
                    f"{_w(sw_lo.gpu_zone_headroom_watts)} (double-wide: "
                    f"{_w(dw_lo.gpu_zone_headroom_watts)})."
                ),
            ),
            psus,
            population="sw", cards=SW_CARDS, line_volts=LINE_LOW, powered=True,
        ),
        _state(
            9, "refail", "The same supply fails, and the grids still hold",
            L(
                novice=(
                    "The same supply fails again. As before, one power feed is "
                    "left with two working supplies for the bottom layer, and "
                    f"two supplies give {_w(sw_fail.gpu_zone_guaranteed_watts)}. "
                    "This time that is enough. The budget with sixteen thin "
                    f"cards is {_w(sw_fail.gpu_zone_load_watts)}, so even if the "
                    "other feed went dark there would be "
                    f"{_w(sw_fail.gpu_zone_headroom_watts)} to spare. Same box, "
                    "same supplies, same voltage, same failure. With the thick "
                    "cards the server was "
                    f"{_w(-dw_fail.gpu_zone_headroom_watts)} short at this "
                    "point. What changed the answer was which cards were put in "
                    "the slots."
                ),
                standard=(
                    "PSU 3 fails again. The smaller grid again has two GPU-zone "
                    f"supplies, {_w(sw_fail.gpu_zone_guaranteed_watts)}. This "
                    f"time the zone's budget is {_w(sw_fail.gpu_zone_load_watts)}, "
                    f"so headroom is still {_w(sw_fail.gpu_zone_headroom_watts)} "
                    "and the zone would ride through the loss of a grid as well. "
                    "With eight double-wide cards the same chassis, supplies, "
                    "line voltage and failure left it "
                    f"{_w(-dw_fail.gpu_zone_headroom_watts)} short. The slot "
                    "choice decided the supply story, the fan story and the "
                    "inlet-air story. For the inlet limit the card model matters "
                    "too: Dell allows 35 C with eight Gaudi 3 cards at the same "
                    "600 W."
                ),
                expert=(
                    "PSU 3 down again. Smaller grid "
                    f"{_w(sw_fail.gpu_zone_guaranteed_watts)} against "
                    f"{_w(sw_fail.gpu_zone_load_watts)}: headroom "
                    f"{_w(sw_fail.gpu_zone_headroom_watts)}, still grid "
                    f"redundant. Double-wide at this point: "
                    f"{_w(dw_fail.gpu_zone_headroom_watts)}."
                ),
            ),
            gpu_psus + sw,
            population="sw", cards=SW_CARDS, line_volts=LINE_LOW, powered=True,
            failed=(FAILED_PSU,), cycle_cost=2,
        ),
    ]
