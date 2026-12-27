"""The narrated tour of the Pro Max Slim: pure data.

Seven beats over the map of the three ceilings, pinned to the default trace
(125 W cooler, one rail). The signature beat is ``three-ceilings``: at the
peak step the card sits under the slot's limit, the processor is held by the
rail, and the sum is under the supply's rating by a few watts.

Layers: 0 what the box is (inlet, supply, end view); 1 how power is handed
out (rails, slot); 2 what spends it.
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .engine import simulate
from .leveling import L
from .models import TowerAnatomy

SIGNATURE_STEP_ID = "three-ceilings"

_OUTSIDE = 0
_DISTRIBUTION = 1
_CONSUMERS = 2

_TRACE = {s.phase: s for s in simulate()}


def layer_map(anatomy: TowerAnatomy) -> dict[str, int]:
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"wall", "supply", "chassis"}:
            layers[region.id] = _OUTSIDE
        elif region.kind in {"rail", "slot"}:
            layers[region.id] = _DISTRIBUTION
        else:
            layers[region.id] = _CONSUMERS
    return layers


def build_tour(anatomy: TowerAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    peak, long = _TRACE["peak"], _TRACE["sustained"]

    steps = [
        TourStep(
            id="a-box-95-mm-wide",
            title="The tower's processors in a 95 mm box",
            script=L(
                novice=(
                    "This is the Dell Pro Max Slim, a workstation only 95 millimetres wide. It takes the "
                    "same family of processors as Dell's big tower. On the right you can see the box from "
                    "the end, with a short graphics card drawn to the same scale: it only just fits "
                    "across. The power supply along the top is rated for 360 watts. This tour is about "
                    "the three smaller limits you meet before that number."
                ),
                standard=(
                    "The Pro Max Slim, FCS1250: the Tower T2's processor family in a 95 mm-wide chassis "
                    "with one half-height x16 slot and a 360 W supply. The end view on the right shows why "
                    "the cards are low-profile. The question: what binds before the supply's label does?"
                ),
                expert="FCS1250, 95 mm, HH x16, 360 W. Which ceiling binds first?",
            ),
            camera=whole_map(anatomy),
            region_ids=["chassis-width", "card-height"],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="one-supply-three-rails",
            title="One supply, three rails",
            script=L(
                novice=(
                    "The power button. The supply's 360 watts do not come out as one pool. They leave along "
                    "three lines, called rails. Two can carry 18 amps each and the third 13 amps. A part "
                    "fed by one line can only draw what that line carries, however much the others have "
                    "spare. Dell's manual gives these figures but not which line goes where."
                ),
                standard=(
                    "The rails come up. Dell's manual gives the 360 W unit three 12 V rails, 18 A, 18 A "
                    "and 13 A: 216, 216 and 156 W. A load is bounded by its own rail as well as by the "
                    "total. The manual does not say which rail feeds what."
                ),
                expert="12VA/12VB/12VC: 18/18/13 A. Mapping unpublished.",
            ),
            camera=frame("psu", "rail-12va", "rail-12vb", "rail-12vc", "ac-inlet"),
            region_ids=["psu", "rail-12va", "rail-12vb", "rail-12vc"],
            layer_reveal=_DISTRIBUTION,
            trace_cursor=1,
            duration_ms=26_000,
        ),
        TourStep(
            id="the-slot-picks-the-card",
            title="The slot picks the card",
            script=L(
                novice=(
                    "The first limit. The graphics card sits in a socket called a slot, and it has no "
                    "power cable of its own. The slot can give at most 75 watts. So every card Dell offers "
                    "here is a short one that needs no more than that. The machine is idle now, so nothing "
                    "is near any limit yet."
                ),
                standard=(
                    "First ceiling: the slot. No option has a power cable, so a x16 slot's 75 W bounds the "
                    "card, and the chassis width bounds its height. The two cards NVIDIA rates highest "
                    "here are 70 W. At idle nothing is near it."
                ),
                expert="Ceiling 1: 75 W slot-only, HH. Top offered 70 W.",
            ),
            camera=frame("gpu", "pcie-slot", "pcie-other", "card-height"),
            region_ids=["gpu", "pcie-slot"],
            layer_reveal=_CONSUMERS,
            trace_cursor=4,
            duration_ms=24_000,
        ),
        TourStep(
            id="one-line-to-the-processor",
            title="The rail may hold the processor back",
            script=L(
                novice=(
                    "A heavy job starts on the processor. Intel allows this processor 250 watts in a "
                    "sprint. But if it is fed by one 18 amp line, that line carries 216 watts, and after "
                    f"the losses on the way the processor receives {peak.cpu_watts:g}. Whether it really is "
                    "one line is an assumption here, and the page lets you change it."
                ),
                standard=(
                    "Second ceiling: the rail. The processor asks for Intel's 250 W. From one 18 A rail at "
                    f"an estimated 90% regulator efficiency the socket gets {peak.cpu_watts:g} W. The board "
                    "has two 4-pin processor connectors, and whether they share a rail is not published."
                ),
                expert=f"Ceiling 2: 18 A x 12 V x 0.9 = {peak.cpu_watts:g} W. ATX CPU1/CPU2 mapping unpublished.",
            ),
            camera=frame("cpu", "rail-12va", "cooler-125"),
            region_ids=["cpu", "rail-12va"],
            layer_reveal=_CONSUMERS,
            trace_cursor=5,
            duration_ms=26_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The graphics card is about to reach 70 watts. This page guesses 90 watts for "
                        f"everything else, and the processor is getting {peak.cpu_watts:g} watts. Out of "
                        "360 watts, what will be left over?"
                    ),
                    standard=(
                        f"Card at 70 W, rest at 90 W (estimate), processor at {peak.cpu_watts:g} W on one "
                        "rail. What headroom is left under 360 W?"
                    ),
                    expert=f"Headroom at {peak.cpu_watts:g} + 70 + 90?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice=f"{peak.headroom_watts:g} watts, so the machine is very nearly full",
                        standard=f"{peak.headroom_watts:g} W: the sum is {peak.dc_watts:g} W",
                        expert=f"{peak.headroom_watts:g} W",
                    ), correct=True),
                    TourChoice(text=L(
                        novice="About 100 watts, leaving comfortable room",
                        standard="About 100 W of comfortable margin",
                        expert="~100 W",
                    ), correct=False),
                    TourChoice(text=L(
                        novice="None, because it needs 50 watts more than the supply has",
                        standard="None: the build is 50 W over the rating",
                        expert="-50 W",
                    ), correct=False),
                ],
                explanation=L(
                    novice=(
                        f"The parts add up to {peak.dc_watts:g} watts, leaving {peak.headroom_watts:g}. The "
                        "answer of 50 watts too many is what would happen if nothing held the processor "
                        "back."
                    ),
                    standard=(
                        f"{peak.cpu_watts:g} + 70 + 90 = {peak.dc_watts:g} W, {peak.headroom_watts:g} W "
                        "spare. Uncapped, the same build asks 410 W, 50 W over."
                    ),
                    expert=f"{peak.dc_watts:g}/360. Uncapped 410.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Three ceilings, none of them the label",
            script=L(
                novice=(
                    "This is the busiest moment, and all three limits are on the page. The card uses 70 "
                    f"watts of the slot's 75. The processor is held at {peak.cpu_watts:g} watts by its "
                    "line from the supply, not by its own 250 watt limit. The machine as a whole uses "
                    f"{peak.dc_watts:g} of 360 watts, only {peak.headroom_watts:g} to spare. If the "
                    "processor were fed by two lines, the total itself would become the limit."
                ),
                standard=(
                    f"Peak. Slot: card at 70 W of 75. Rail: processor at {peak.cpu_watts:g} W, not 250. "
                    f"Total: {peak.dc_watts:g} of 360 W, {peak.headroom_watts:g} W spare. Split the "
                    "processor across two rails and the total binds instead, at 200 W."
                ),
                expert=(
                    f"70/75 slot; CPU {peak.cpu_watts:g} rail-bound; DC {peak.dc_watts:g}/360. Two-rail: "
                    "total binds at 200 W."
                ),
            ),
            camera=frame("psu", "rail-12va", "cpu", "gpu", "pcie-slot"),
            region_ids=["psu", "rail-12va", "cpu", "gpu", "pcie-slot"],
            layer_reveal=_CONSUMERS,
            trace_cursor=7,
            duration_ms=30_000,
        ),
        TourStep(
            id="the-cooler-picks-the-hours",
            title="The cooler picks the hours",
            script=L(
                novice=(
                    "Hours later, a different part is in charge. The cooler has warmed up, and the "
                    f"processor runs at {long.cpu_watts:g} watts, which is what this cooler can carry away. "
                    "With the smaller cooler it would settle at 65 watts, even though the processor is "
                    "labelled 125. Try the cooler setting on the main page."
                ),
                standard=(
                    f"Hours in, the processor is at {long.cpu_watts:g} W, the 125 W cooler's figure. On the "
                    "65 W cooler the same 285K settles near 65 W. The cooler's name is read as its "
                    "capacity, which is an assumption: Dell publishes no thermal resistance."
                ),
                expert=f"Sustained {long.cpu_watts:g} W (cooler). 65 W cooler: 65 W.",
            ),
            camera=frame("cpu", "cooler-125", "cooler-65"),
            region_ids=["cpu", "cooler-125"],
            layer_reveal=_CONSUMERS,
            trace_cursor=8,
            duration_ms=26_000,
        ),
        TourStep(
            id="what-dell-has-not-said",
            title="What is still open",
            script=L(
                novice=(
                    "The job ends. Every card Dell offers can be powered by the slot, so that count stays "
                    "at zero. Two things remain unknown: which line feeds the processor, and whether the "
                    "machine is set to hold the processor back for its cooler. Before ordering a 125 watt "
                    "processor for long, heavy work, ask Dell both questions."
                ),
                standard=(
                    "Idle again. Zero offered builds exceed the slot. Open: the processor's rail mapping "
                    "and the firmware's processor limits per cooler. For a 125 W part under long load, ask "
                    "Dell both before ordering."
                ),
                expert="Unsupported 0. Open: CPU rail mapping, per-cooler PL1/PL2.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=9,
            duration_ms=22_000,
        ),
    ]

    return Tour(
        id="promax-slim-tour",
        title="Inside a Pro Max Slim: three ceilings",
        intro=L(
            novice="A guided walk through a slim workstation and the three limits inside it.",
            standard="A narrated walk through the Slim's three ceilings: the slot, the rail and the cooler.",
            expert="Slot, rail, cooler. Pause to explore.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: TowerAnatomy) -> TourResponse:
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
