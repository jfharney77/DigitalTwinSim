"""Pure trace engine for the PowerEdge R760xa: from a racked server to a
finished GPU job.

The one idea: the front GPU cards take the coldest air in the room, and what
they add to it is what the processors and memory behind them breathe.

    rise (K) = front GPU watts / (rho x cp x Q)

with rho x cp about 1,160 J per cubic metre per kelvin for room air and Q the
air through the GPU zone. Dell publishes no airflow figure for this server, so
Q is an estimate that scales with fan speed, and the rise is illustrative. The
formula also assumes the processors breathe only the air that passed the
cards; air coming through the drive bay between them would lower it.

Same purity rule as every engine here: no FastAPI, no IO, no timers. Cards
draw nothing until the driver initialises them, a simplification: a real card
draws a little as soon as its slot has power.
"""

from __future__ import annotations

from typing import NamedTuple

from .anatomy import front_card_regions, rear_card_regions
from .builds import BUILDS, DEFAULT_BUILD, Build, peers
from .leveling import L
from .models import (
    BuildInfo,
    CardSlot,
    FlowPoint,
    PowerOnResponse,
    PowerOnState,
)

#: Density times specific heat of room air, J/(m^3 K).
RHO_CP = 1160.0
#: Cubic feet per minute to cubic metres per second.
CFM_TO_M3S = 0.000471947
#: Estimate: air through the GPU zone with the six fans at 100%.
GPU_ZONE_CFM_FULL = 150
#: Illustrative room temperature.
ROOM_C = 25.0
#: Estimates for everything that is not a GPU or a processor: a fixed part
#: (memory, drives, NIC, board) and fans that rise with the cube of speed.
PLATFORM_BASE_W = 150
FANS_FULL_W = 250
STANDBY_W = 25

FLOW_SENSITIVITY_CFM = (100, 150, 200, 250)

INTRO = L(
    novice=(
        "This server is two standard shelf units tall and holds graphics "
        "processors (GPUs, chips built to do very many sums at once) at its "
        "front, where the cold air comes in. That is good for the GPUs and less "
        "good for everything behind them: the two main processors and the "
        "memory get the air after the GPUs have warmed it. Play the trace and "
        "watch that warming appear when the cards start work."
    ),
    standard=(
        "A 2U two-socket server with its GPU risers at the front. The cards take "
        "the coldest air in the room, and whatever they heat is what the "
        "processors and memory behind them breathe. Play the trace from a "
        "racked server to a finished job and watch the temperature the cards "
        "add to that air: zero until the driver wakes them, highest with all of "
        "them at full power."
    ),
    expert=(
        "Front-GPU 2U. Watch processor inlet rise against room: P_front / "
        "(rho cp Q), Q estimated."
    ),
)

ASSUMPTIONS = [
    f"Airflow through the GPU zone: {GPU_ZONE_CFM_FULL} CFM at full fan speed, scaled with fan speed. "
    "An estimate; Dell publishes none for this server.",
    f"Room temperature {ROOM_C:.0f} degrees C.",
    "The processors are assumed to breathe only air that passed the front cards, so the rise is an upper figure.",
    "Processor, platform and fan watts are estimates. Cards draw nothing until the driver starts them.",
]


def inlet_rise_c(front_gpu_watts: float, cfm: float) -> float:
    """The temperature added to the air that passes ``front_gpu_watts``."""
    if front_gpu_watts <= 0:
        return 0.0
    return front_gpu_watts / (RHO_CP * cfm * CFM_TO_M3S)


class _Phase(NamedTuple):
    phase: str
    label: str
    fan_percent: int
    gpu_fraction: float    # of each card's rated watts
    cpu_w: int             # per processor; 0 before the host is on
    elapsed_s: int
    regions: tuple[str, ...]
    description: str


# Region groups: "front", "rear" expand to the build's card positions.
FANS = tuple(f"fan-{i}" for i in range(6))
DIMMS = ("dimm-a1", "dimm-a2", "dimm-b1", "dimm-b2")


def _phases(build: Build) -> list[_Phase]:
    p = peers(build)
    share = p.cross_socket / p.total if p.total else 0.0
    bridge = (
        L(standard=(
            "The bridge joins the two cards on each riser, so those pairs leave "
            "the PCIe lanes. It removes none of the crossing pairs, which were "
            "never on one processor."
        ), novice=(
            "A bridge is a small connector plugged straight between two "
            "neighbouring cards. It gives each such pair a private road. The "
            "pairs that had to cross between the two processors still do, "
            "because no bridge reaches from one side of the case to the other."
        ), expert="Bridge offloads same-riser pairs only; cross-socket count unchanged.")
        if p.bridged else ""
    )
    exchange = L(
        novice=(
            "The cards now swap results with each other, every card with every "
            f"other one: {p.total} pairs. Each card hangs off one of the two main "
            f"processors. For {p.cross_socket} of those pairs the two cards hang "
            "off different processors, so their data has to cross the link "
            "between the processors on the way."
        ),
        standard=(
            f"An all-to-all among {len(build.fitted)} cards has {p.total} pairs. Each "
            "card's PCIe lanes belong to one processor, and "
            f"{p.cross_socket} of the pairs ({share:.0%}) sit on different ones, so "
            "their traffic crosses the processor-to-processor link. Counted from "
            "the wiring, not timed."
        ),
        expert=f"All-to-all: {p.cross_socket}/{p.total} pairs cross sockets ({share:.0%}). Counted, not timed.",
    )
    if bridge:
        exchange = f"{exchange} {bridge}"
    front = ("front",)
    both = ("front", "rear")
    return [
        _Phase("racked", "Racked and cabled", 0, 0.0, 0, 0, (), L(
            novice=(
                "The server is bolted into the rack and its cables are in, but no "
                "power has arrived yet. Nothing turns and nothing is warm. The "
                "graphics cards sit at the front, the two main processors sit "
                "behind them, and the cold air will come from the front."
            ),
            standard=(
                "Racked and cabled, no power yet. The GPU cards sit at the front "
                "of the chassis, ahead of the fans, processors and memory in the "
                "airflow."
            ),
            expert="Racked, unpowered. GPUs upstream of CPUs and DIMMs.",
        )),
        _Phase("power", "Standby power and iDRAC", 0, 0.0, 0, 30, ("psu1", "psu2", "idrac"), L(
            novice=(
                "The two power supplies wake a small management computer called "
                "iDRAC, which watches over the server even while the main machine "
                "is off. The graphics cards are not doing anything yet."
            ),
            standard=(
                "The supplies bring up standby power and iDRAC, the management "
                "controller, boots. The host is off and the cards draw nothing "
                "that this twin counts."
            ),
            expert="Standby up, iDRAC booted, host off.",
        )),
        _Phase("power", "Host power on", 60, 0.0, 150, 45, ("psu1", "psu2", *FANS, "board"), L(
            novice=(
                "The power button is pressed. The main power comes on and the six "
                "fans start to turn, pulling air in at the front, past the card "
                "positions, then over the processors and out of the back."
            ),
            standard=(
                "Main power comes up and the six fans start: air enters at the "
                "front, passes the GPU cages, then the processors and memory, and "
                "leaves at the rear."
            ),
            expert="Main rails up, six STD fans, front to rear.",
        )),
        _Phase("post", "Memory training", 60, 0.0, 150, 165, ("cpu1", "cpu2", *DIMMS), L(
            novice=(
                "The two processors test and tune the memory sticks beside them. "
                "This takes a while. The fans run, and the cards are still "
                "waiting."
            ),
            standard=(
                "Both processors train their DDR5 channels, the longest stretch of "
                "start-up here. The cards are not yet addressed."
            ),
            expert="DDR5 training on both sockets.",
        )),
        _Phase("post", "PCIe slots found", 50, 0.0, 130, 195, ("cpu1", "cpu2", *both), L(
            novice=(
                "The server now looks for every card. It finds each one on the "
                "wires of one particular processor: the cards on one side of the "
                "front belong to the first processor and those on the other side "
                "to the second. This is fixed by where the wires run."
            ),
            standard=(
                "PCIe enumeration puts every card on one processor's lanes: "
                "riser RF1 on processor 1 and RF2 on processor 2, with the rear "
                "risers split the same way."
            ),
            expert="Enumeration: RF1x/R1V on CPU 1, RF2x/R4T on CPU 2.",
        )),
        _Phase("gpuinit", "GPU driver starts the cards", 40, 0.15, 80, 240, both, L(
            novice=(
                "The operating system is up and loads the software that drives "
                "the graphics cards. The cards wake and draw some power even while "
                "they wait. For the first time the air reaching the processors is "
                "warmer than the air entering the case."
            ),
            standard=(
                "The GPU driver initialises the cards. Even idle they draw power, "
                "and the air reaching the processors is now warmer than the room "
                "for the first time."
            ),
            expert="Driver init; idle card watts; inlet rise goes non-zero.",
        )),
        _Phase("load", "Weights loaded into the cards", 70, 0.4, 150, 300, (*both, "backplane", "cpu1", "cpu2"), L(
            novice=(
                "A job arrives. Its large table of numbers is read from the drives "
                "and copied into each card's own memory. The cards work harder, the "
                "fans speed up, and the air behind the cards grows warmer."
            ),
            standard=(
                "The job reads its weights from the drives and copies them into "
                "each card. Card power rises, the fans follow, and so does the "
                "processors' inlet temperature."
            ),
            expert="Weights staged; card power and fans ramp.",
        )),
        _Phase("load", "Cards exchange results", 85, 0.7, 180, 360, (*both, "cpu1", "cpu2"), exchange),
        _Phase("sustained", "All cards at full power", 100, 1.0, 225, 600, (*both, *FANS, "cpu1", "cpu2", *DIMMS), L(
            novice=(
                "Every card is now working as hard as it is allowed to, and the "
                "fans run flat out. The cards' heat all goes into the air, and "
                "that air goes on to the processors and memory. This is the "
                "warmest they will be fed during the whole job."
            ),
            standard=(
                "Every card is at its rated power and the fans are at full speed. "
                "The cards' heat goes into the air first and the processors and "
                "memory breathe the result: the largest rise of the trace."
            ),
            expert="Cards at rated power, fans 100%, peak inlet rise.",
        )),
        _Phase("sustained", "Supplies checked against the load", 100, 1.0, 225, 630, ("psu1", "psu2", *front), L(
            novice=(
                "There are two power supplies so that the server can lose one and "
                "keep going. That only works if one supply alone can carry "
                "everything the server is drawing now. The counter says whether it "
                "can for this build."
            ),
            standard=(
                "Two supplies are redundant only while one alone can carry the "
                "load. The counter compares the draw now with one supply's rating "
                "at this input voltage."
            ),
            expert="Redundancy check: draw against one supply's rating.",
        )),
        _Phase("done", "Job finished", 40, 0.15, 80, 660, ("cpu1", "cpu2", *both), L(
            novice=(
                "The job is over. The cards fall back to waiting, the fans slow "
                "down, and the air reaching the processors cools again, though it "
                "is still a little warmer than the room."
            ),
            standard=(
                "The job ends, the cards drop to idle and the fans ease. The rise "
                "falls back but not to zero while idle cards still draw power."
            ),
            expert="Job done; idle cards, residual rise.",
        )),
    ]


def _expand(build: Build, ids: tuple[str, ...]) -> list[str]:
    out: list[str] = []
    for rid in ids:
        if rid == "front":
            out.extend(front_card_regions(build))
        elif rid == "rear":
            out.extend(rear_card_regions(build))
        else:
            out.append(rid)
    return list(dict.fromkeys(out))


_MAX_DWELL = 6
_DWELL_BANDS = ((15, 1), (30, 2), (60, 3), (100, 4), (150, 5))


def _dwell_ticks(seconds: int) -> int:
    for limit, ticks in _DWELL_BANDS:
        if seconds <= limit:
            return ticks
    return _MAX_DWELL


def simulate(build_id: str = DEFAULT_BUILD) -> list[PowerOnState]:
    """One build's journey from the rack to the end of a GPU job."""
    build = BUILDS[build_id]
    p = peers(build)
    share = p.cross_socket / p.total if p.total else 0.0
    out: list[PowerOnState] = []
    previous = 0
    enumerated = False
    for step, ph in enumerate(_phases(build)):
        host_on = ph.cpu_w > 0
        cards = [round(f.card.watts * ph.gpu_fraction) for f in build.fitted]
        front_w = sum(w for f, w in zip(build.fitted, cards) if f.front)
        cfm = GPU_ZONE_CFM_FULL * ph.fan_percent / 100
        rise = inlet_rise_c(front_w, cfm)
        if host_on:
            platform = PLATFORM_BASE_W + round(FANS_FULL_W * (ph.fan_percent / 100) ** 3)
            power = sum(cards) + 2 * ph.cpu_w + platform
        else:
            power = STANDBY_W if ph.phase == "power" else 0
        enumerated = enumerated or "PCIe" in ph.label
        out.append(PowerOnState(
            step=step,
            phase=ph.phase,
            label=ph.label,
            description=ph.description,
            active_regions=_expand(build, ph.regions),
            power_watts=power,
            fan_percent=ph.fan_percent,
            elapsed_seconds=ph.elapsed_s,
            cycle_cost=_dwell_ticks(ph.elapsed_s - previous),
            gpu_watts=cards,
            front_gpu_watts=front_w,
            cpu_watts=(ph.cpu_w, ph.cpu_w),
            gpu_zone_cfm=cfm,
            processor_inlet_above_room_c=round(rise, 1),
            processor_inlet_c=round(ROOM_C + rise, 1),
            peer_bytes_cross_socket=round(share, 3) if enumerated else 0.0,
            peer_pairs_total=p.total if enumerated else 0,
            peer_pairs_cross_socket=p.cross_socket if enumerated else 0,
            peer_pairs_bridged=p.bridged if enumerated else 0,
            gpu_bridge=build.bridge,
            psu_rating_w=build.supply.rating_w,
            one_supply_covers=power <= build.supply.rating_w,
        ))
        previous = ph.elapsed_s
    return out


def build_info(build: Build) -> BuildInfo:
    return BuildInfo(
        id=build.id,
        label=build.label,
        config=build.config,
        bridge=build.bridge,
        card=build.card.name,
        card_watts=build.card.watts,
        card_watts_basis=build.card.watts_basis,
        cpu_tdp_w=build.cpu_tdp_w,
        supply=build.supply.label,
        psu_rating_w=build.supply.rating_w,
        cards=[
            CardSlot(slot=f.slot, riser=f.riser, cpu=f.cpu, card=f.card.name,
                     watts=f.card.watts, front=f.front)
            for f in build.fitted
        ],
    )


def response(build_id: str = DEFAULT_BUILD) -> PowerOnResponse:
    """The trace with the build it was run for."""
    build = BUILDS[build_id]
    front_w = sum(f.card.watts for f in build.fitted if f.front)
    return PowerOnResponse(
        intro=INTRO,
        trace=simulate(build_id),
        build=build_info(build),
        flow_sensitivity=[
            FlowPoint(cfm=cfm, rise_c=round(inlet_rise_c(front_w, cfm), 1))
            for cfm in FLOW_SENSITIVITY_CFM
        ],
        assumptions=list(ASSUMPTIONS),
    )
