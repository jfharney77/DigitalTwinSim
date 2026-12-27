"""The narrated tour of the PowerEdge R760xa, as pure data.

The signature beat is ``gpus-breathe-first``: it pins the step where every
card is at full power and the rise the cards add to the processors' air is at
its largest.

Layers: 0 is what you can reach with the lid on (drive cage, supplies, ear
panels, boot and network modules), 1 is under the lid (GPU cages, fans, board,
iDRAC, rear risers), 2 is under the air shroud (processors and DIMMs).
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

from .anatomy import ANATOMY, SOURCES
from .leveling import L
from .models import ChassisAnatomy

SIGNATURE_STEP_ID = "gpus-breathe-first"

_OUTSIDE = 0
_LID = 1
_SHROUD = 2


def layer_map(anatomy: ChassisAnatomy) -> dict[str, int]:
    outside = {"backplane", "boss", "ocp", "psu1", "psu2", "ear-left", "ear-right"}
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"cpu", "memory"}:
            layers[region.id] = _SHROUD
        elif region.id in outside:
            layers[region.id] = _OUTSIDE
        else:
            layers[region.id] = _LID
    return layers


def build_tour(anatomy: ChassisAnatomy) -> Tour:
    cards = [r.id for r in anatomy.regions if r.id in ("gpu-31", "gpu-33", "gpu-36", "gpu-38")]
    fans = [f"fan-{i}" for i in range(6)]

    def frame(*ids: str, pad: float = 3.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="racked",
            title="A 2U server built around four cards",
            script=L(
                novice=(
                    "This is a Dell PowerEdge R760xa, a server two standard "
                    "shelf units tall, seen from above with its front on the "
                    "left. It is built to carry up to four large graphics "
                    "processors, the chips that do the heavy arithmetic in "
                    "artificial intelligence. It is in the rack with its "
                    "cables in and no power yet."
                ),
                standard=(
                    "The Dell PowerEdge R760xa, a two-socket 2U server from "
                    "above with the front on the left. It takes up to four "
                    "double-width GPUs. Racked and cabled, not yet powered."
                ),
                expert="R760xa, 2U 2S, up to 4 DW GPUs. Unpowered.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=22_000,
        ),
        TourStep(
            id="cards-at-the-front",
            title="The cards sit where the cold air comes in",
            script=L(
                novice=(
                    "Lift the lid. The graphics cards are not at the back where "
                    "you might look for them. They are at the very front, two on "
                    "each side of the drive slots, right where cold air from the "
                    "room enters. The power has come on and the fans are starting."
                ),
                standard=(
                    "Lid off. The GPU risers are at the front, one each side of "
                    "the drive cage, so the cards take room air directly. Main "
                    "power is up and the fans are starting."
                ),
                expert="Front GPU risers RF1A/RF2A.",
            ),
            camera=CameraTarget(x=0, y=0, w=42, h=46),
            region_ids=cards,
            layer_reveal=_LID,
            trace_cursor=2,
            duration_ms=26_000,
        ),
        TourStep(
            id="each-card-has-a-processor",
            title="Each card belongs to one processor",
            script=L(
                novice=(
                    "Each card's wires lead to just one of the two main "
                    "processors: the pair on one side to the first, the pair on "
                    "the other to the second. When all four swap data with each "
                    "other there are six possible pairs, and four of those pairs "
                    "must go across the link between the two processors."
                ),
                standard=(
                    "Riser RF1A hangs off processor 1 and RF2A off processor 2. "
                    "Among four cards there are six pairs, and four of them cross "
                    "the processor-to-processor link. A bridge joins only the two "
                    "cards on one riser, which were never among the four."
                ),
                expert="RF1A CPU 1, RF2A CPU 2: 4 of 6 pairs cross. Bridges are intra-riser.",
            ),
            camera=CameraTarget(x=0, y=0, w=70, h=46),
            region_ids=[*cards, "cpu1", "cpu2"],
            layer_reveal=_SHROUD,
            trace_cursor=4,
            duration_ms=28_000,
        ),
        TourStep(
            id="fans-behind-the-cards",
            title="Fans, then processors, behind the cards",
            script=L(
                novice=(
                    "Behind the cards stand six fans, and behind the fans sit "
                    "the two processors and the memory. Air comes in at the "
                    "front and leaves at the back, so it passes the cards first "
                    "and reaches the processors afterwards."
                ),
                standard=(
                    "Six fans stand behind the cards, with the processors and "
                    "DIMMs behind them. The air runs front to rear: cards first, "
                    "processors second."
                ),
                expert="Air path: GPUs, fans, CPUs/DIMMs, rear.",
            ),
            camera=frame(*cards, *fans, "cpu1", "cpu2"),
            region_ids=[*cards, *fans],
            layer_reveal=_SHROUD,
            trace_cursor=4,
            duration_ms=22_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The cards are about to work flat out, turning 1,400 "
                        "watts into heat. The room is at 25 degrees. How warm do "
                        "you think the air is when it reaches the processors?"
                    ),
                    standard=(
                        "The room is at 25 degrees C and the four cards are about "
                        "to draw 1,400 W. What air do the processors get?"
                    ),
                    expert="Processor inlet at 1,400 W of front GPU, 25 C room?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice="Still 25 degrees, because the fans blow the heat away",
                        standard="About 25 degrees C: the fans remove it",
                        expert="~25 C",
                    )),
                    TourChoice(correct=True, text=L(
                        novice="Around 40 degrees, many degrees warmer than the room",
                        standard="Around 42 degrees C",
                        expert="~42 C",
                    )),
                    TourChoice(text=L(
                        novice="Over 90 degrees, nearly boiling",
                        standard="Above 90 degrees C",
                        expert=">90 C",
                    )),
                ],
                explanation=L(
                    novice=(
                        "Fans move the heat along, they do not remove it from the "
                        "air that carries it. On this twin's estimate of the air "
                        "flow, 1,400 watts warms that air by about 17 degrees."
                    ),
                    standard=(
                        "Fans carry the heat in the air to the processors. At an "
                        "estimated 150 CFM, 1,400 W raises it by about 17 K."
                    ),
                    expert="1400 W / (rho cp 0.071 m3/s) = 17 K, Q estimated.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The cards breathe first",
            script=L(
                novice=(
                    "All four cards are at full power. The air takes their heat "
                    "and carries it on to the processors and memory, which now "
                    "breathe air about 17 degrees warmer than the room. That is "
                    "the price of fitting four large cards into a case this "
                    "small. The figure rests on this twin's own estimate of how "
                    "much air the fans move, because Dell does not publish one."
                ),
                standard=(
                    "Every card at full power. The processors and memory breathe "
                    "the cards' exhaust, about 17 K above the room at an "
                    "estimated 150 CFM through the GPU zone. That is the trade "
                    "this chassis makes for four cards in 2U. Dell publishes no "
                    "airflow figure, so read the number as an illustration."
                ),
                expert="Sustained: inlet rise ~17 K at an estimated 150 CFM. Illustrative.",
            ),
            camera=whole_map(anatomy),
            region_ids=[*cards, *fans, "cpu1", "cpu2", "dimm-a1", "dimm-a2", "dimm-b1", "dimm-b2"],
            layer_reveal=_SHROUD,
            trace_cursor=8,
            duration_ms=34_000,
        ),
        TourStep(
            id="two-supplies",
            title="Can one supply carry it?",
            script=L(
                novice=(
                    "At the back are two power supplies. The server is protected "
                    "against losing one only if the other can carry everything "
                    "by itself. With the 2800 watt kind it can. With the smaller "
                    "kind on ordinary 120 volt mains it cannot, and you can try "
                    "that build on the first page."
                ),
                standard=(
                    "Two supplies are redundant only while one can carry the "
                    "load. A 2800 W unit can. A 2400 W unit on 120 V is rated "
                    "1400 W and cannot, which is one of the builds on the first "
                    "page."
                ),
                expert="2800 W: 1+1 holds. 2400 W at low line (1400 W): it does not.",
            ),
            camera=frame("psu1", "psu2", pad=4.0),
            region_ids=["psu1", "psu2"],
            layer_reveal=_SHROUD,
            trace_cursor=9,
            duration_ms=24_000,
        ),
        TourStep(
            id="close-the-lid",
            title="Lid on",
            script=L(
                novice=(
                    "The job ends and the cards go back to waiting. From outside "
                    "it is an ordinary server two shelf units tall. Inside, the "
                    "order of the parts decides which of them gets the cold air."
                ),
                standard=(
                    "The job ends and the cards idle. Outside, an ordinary 2U "
                    "server. Inside, the order of parts front to back decides "
                    "who gets the cold air."
                ),
                expert="Idle. Part order sets the thermal priority.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=10,
            duration_ms=18_000,
        ),
    ]
    return Tour(
        id="r760xa",
        title="PowerEdge R760xa: the cards breathe first",
        intro=L(
            novice="A three-minute look inside a server that puts its graphics cards at the front, and what that does to everything behind them.",
            standard="Three minutes on a front-GPU 2U: what the card position costs the processors.",
            expert="Front-GPU 2U tour: preheat and affinity.",
        ),
        steps=steps,
        sources=[TourSource(label=s.label, url=s.url) for s in SOURCES],
    )


TOUR_RESPONSE = TourResponse(
    tour=build_tour(ANATOMY),
    layers=layer_map(ANATOMY),
    map_width=ANATOMY.width,
    map_height=ANATOMY.height,
)
