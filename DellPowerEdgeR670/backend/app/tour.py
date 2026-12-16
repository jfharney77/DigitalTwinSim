"""The narrated tour of the Dell PowerEdge R670: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: ten beats over
the block map, pinned to the lane-budget trace. The frontend player owns the
clock; nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``).

The signature beat is ``half-the-bytes-cross``: the read runs, the network
card is the ceiling, and half of what it serves crosses UPI because the card
sits on one processor and half the drives on the other. The beat before it
asks the reader to predict that share. The two beats after it add a second
card: the crossing stops only when each card serves its own drives.

Layers (region id -> layer):

    0  the chassis: supplies, slots, OCP, iDRAC, fans, drive bays
    1  the processors, their DIMM banks and the UPI links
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

from .leveling import L
from .models import ServerAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "half-the-bytes-cross"

_CHASSIS = 0
_BOARD = 1


def layer_map(anatomy: ServerAnatomy) -> dict[str, int]:
    return {r.id: _BOARD if r.kind in {"cpu", "dimm", "link"} else _CHASSIS for r in anatomy.regions}


def build_tour(anatomy: ServerAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    drives = [r.id for r in anatomy.regions if r.kind == "storage"]
    front = [d for d in drives if d.startswith("bay-")]
    slots = ["slot-1", "slot-4", "ocp-a", "ocp-b"]
    board = frame("cpu-0", "cpu-1", "dimms-0a", "dimms-1b", "upi")

    steps = [
        TourStep(
            id="one-unit-two-processors",
            title="One rack unit, two processors",
            script=L(
                novice=(
                    "This is the Dell PowerEdge R670, a server about 4.3 "
                    "centimetres tall, seen from above as a map, the back at "
                    "the top and the front at the bottom. It has two Intel "
                    "Xeon 6 processors in the middle and room for twenty flash "
                    "drives across the front. The question this tour answers "
                    "is how those drives, cards and processors are wired "
                    "together, and what that wiring does to data."
                ),
                standard=(
                    "The PowerEdge R670, a 1U two-socket Xeon 6 server, drawn "
                    "as a block map with the rear at the top. Two processors, "
                    "32 DIMM slots, up to 22 E3.S drives and two riser "
                    "configurations. The tour follows one order through its "
                    "PCIe lane budget and one remote read."
                ),
                expert="R670 block map: 2S Xeon 6, 22 E3.S, RC5/RC6. Lane budget, then a remote read.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_CHASSIS,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="twenty-two-drives",
            title="Twenty-two drives, each on lanes of its own",
            script=L(
                novice=(
                    "The order starts with Dell's densest front: twenty slim "
                    "E3.S flash drives, plus two at the back. Each drive is "
                    "wired to a processor by its own bundle of PCIe lanes. "
                    "Dell's pages do not say how many, so the twin assumes "
                    "four, and says so. Twenty-two drives at four lanes ask "
                    "for 88."
                ),
                standard=(
                    "Twenty front and two rear E3.S NVMe drives. Lanes per "
                    "bay are not published; the twin assumes x4, the width "
                    "Dell lists for some E3.S builds of the sibling R470. "
                    "That is 88 lanes before a single card."
                ),
                expert="22 E3.S x 4 (assumed) = 88 lanes.",
            ),
            camera=whole_map(anatomy),
            region_ids=drives,
            layer_reveal=_CHASSIS,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="slots-at-the-back",
            title="Two x16 slots and an OCP slot",
            script=L(
                novice=(
                    "At the back, Dell's standard riser gives two card slots "
                    "and one slot for a network card, sixteen lanes each. "
                    "The order now asks for 136 lanes."
                ),
                standard=(
                    "Riser Config 5: two Gen5 x16 slots and an x8/x16 OCP "
                    "slot, fitted here at x16. Demand: 88 + 48 = 136 lanes."
                ),
                expert="RC5: +48 lanes, 136 total.",
            ),
            camera=frame(*slots),
            region_ids=["slot-1", "slot-4", "ocp-a"],
            layer_reveal=_CHASSIS,
            trace_cursor=1,
            duration_ms=24_000,
        ),
        TourStep(
            id="lanes-are-not-a-pool",
            title="176 lanes, but not in one pool",
            script=L(
                novice=(
                    "Now the two processors. Intel says each Xeon 6 here has "
                    "88 lanes, so together they have 176, more than the 136 "
                    "asked for. But the lanes cannot be shared: each drive "
                    "and card is wired to one processor, and that one has to "
                    "have room for it."
                ),
                standard=(
                    "Two Xeon 6 processors: Intel's ark gives 88 PCIe 5.0 "
                    "lanes for the 6787P and the 6780E, 176 in all against "
                    "136. Lanes are per socket: the budget has to close on "
                    "each processor separately."
                ),
                expert="2 x 88 = 176 vs 136; must close per socket.",
            ),
            camera=board,
            region_ids=["cpu-0", "cpu-1"],
            layer_reveal=_BOARD,
            trace_cursor=2,
            duration_ms=28_000,
        ),
        TourStep(
            id="whose-lanes",
            title="Whose lanes each device rides",
            script=L(
                novice=(
                    "Which part hangs off which processor? A seller's copy of "
                    "Dell's table puts card slot 4 and the network slot on "
                    "processor 0 and card slot 1 on processor 1. That is a "
                    "third party's word, because Dell's own manual pages "
                    "would not load. Nobody says where the drives go, so the "
                    "twin puts eleven on each processor."
                ),
                standard=(
                    "The lane map: slot 4 and OCP A on processor 0, slot 1 "
                    "on processor 1, from a reseller's copy of Dell's riser "
                    "table (third-party). Drive wiring is unpublished; the "
                    "twin splits the 22 drives 11 and 11."
                ),
                expert="Slot 4 + OCP A -> CPU0; slot 1 -> CPU1 (third-party). Drives 11/11 (assumed).",
            ),
            camera=whole_map(anatomy),
            region_ids=["cpu-0", "cpu-1", "slot-1", "slot-4", "ocp-a", *front],
            layer_reveal=_BOARD,
            trace_cursor=3,
            duration_ms=28_000,
        ),
        TourStep(
            id="it-fits",
            title="It fits: 76 and 60 of 88",
            script=L(
                novice=(
                    "Add it up per processor. Processor 0 carries eleven "
                    "drives, slot 4 and the network slot: 76 of its 88 "
                    "lanes. Processor 1 carries eleven drives and slot 1: "
                    "60. Both fit, so the order can be built, on the twin's "
                    "guess about the drives."
                ),
                standard=(
                    "Per socket: processor 0 76 of 88, processor 1 60 of 88. "
                    "Buildable, with the drive half of each sum resting on "
                    "the twin's placement."
                ),
                expert="CPU0 76/88, CPU1 60/88. Buildable.",
            ),
            camera=board,
            region_ids=["cpu-0", "cpu-1"],
            layer_reveal=_BOARD,
            trace_cursor=4,
            duration_ms=26_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Next the server sends data out through its one "
                        "network card, which sits on processor 0. Every file "
                        "is spread over all 22 drives, and half of them are "
                        "on processor 1. "
                        "What share of the bytes the card sends has to cross "
                        "between the processors first?"
                    ),
                    standard=(
                        "A remote read, striped over all drives, runs through "
                        "the one OCP card on processor 0, with the drives "
                        "split 11 and 11. What share of the served bytes "
                        "crosses UPI?"
                    ),
                    expert="Striped, one NIC on CPU0, drives 11/11: UPI share of served bytes?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice="None: the processors share their lanes, so nothing has to cross",
                        standard="None: lanes are pooled across sockets",
                        expert="0%",
                    )),
                    TourChoice(correct=True, text=L(
                        novice="Half: every byte from a drive on processor 1 crosses to reach the card",
                        standard="Half: the processor-1 drives' share",
                        expert="50%",
                    )),
                    TourChoice(text=L(
                        novice="All of it: every byte goes through both processors",
                        standard="All of it",
                        expert="100%",
                    )),
                ],
                explanation=L(
                    novice=(
                        "Half. The card is wired to processor 0, so the data "
                        "from the eleven drives on processor 1 has to cross "
                        "the link between the processors on its way out: 25 "
                        "of the 50 gigabytes a second. That is because the "
                        "data is spread over every drive; where it is kept "
                        "decides the share."
                    ),
                    standard=(
                        "Half: the processor-1 drives' bytes cross UPI to "
                        "reach the card on processor 0, 25 of 50 GB/s. It "
                        "follows from striping; placement decides the share."
                    ),
                    expert="50%: 25 of 50 GB/s crosses, because the read is striped.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Half the bytes cross between the processors",
            script=L(
                novice=(
                    "The read runs, with every file spread over all 22 "
                    "drives. The drives together could send at most "
                    "346.6 gigabytes a second over their lanes; the twin's "
                    "example network card sends at most 50. So the network "
                    "is the ceiling, about a seventh of what the drives can "
                    "read. And because the card is on processor 0, every "
                    "byte from the drives on processor 1 crosses the link "
                    "between the processors: 25 gigabytes a second, half of "
                    "everything served. Had the data been kept on processor "
                    "0's drives, none would cross."
                ),
                standard=(
                    "A remote read, striped over all drives, through one "
                    "OCP card. Drive-side ceiling "
                    "346.6 GB/s; network ceiling 50 GB/s for an illustrative "
                    "2 x 200 GbE card, so the box serves at most 50, about "
                    "one seventh. The card rides processor 0, so the "
                    "processor-1 drives' bytes cross UPI: 25 GB/s, half of "
                    "every served byte. Data kept on processor 0's drives "
                    "would cross nothing."
                ),
                expert="Striped: 346.6 vs 50 GB/s (6.9x). 25 GB/s, 50% of served, crosses UPI.",
            ),
            camera=whole_map(anatomy),
            region_ids=["ocp-a", "upi", "cpu-0", "cpu-1", *drives],
            layer_reveal=_BOARD,
            trace_cursor=5,
            duration_ms=34_000,
        ),
        TourStep(
            id="a-card-on-each-processor",
            title="A second card, each serving its own drives",
            script=L(
                novice=(
                    "Dell's other riser, Riser Config 6, adds a second "
                    "network slot, which the seller's table puts on "
                    "processor 1. The software then has to make each card "
                    "send only the data on its own processor's drives. "
                    "Arranged like that, nothing crosses. The network ceiling "
                    "doubles to 100, and the order now asks for 152 lanes, "
                    "76 on each processor."
                ),
                standard=(
                    "Riser Config 6 adds a second OCP slot on processor 1 "
                    "(third-party). With each card serving its own socket's "
                    "drives, 0 GB/s crosses UPI, the network ceiling is 100 "
                    "GB/s, and demand is 152 of 176 lanes, 76 each."
                ),
                expert="RC6: NIC per socket, aligned: 0% cross, 100 GB/s, 152/176 (76/76).",
            ),
            camera=whole_map(anatomy),
            region_ids=["ocp-a", "ocp-b", "cpu-0", "cpu-1"],
            layer_reveal=_BOARD,
            trace_cursor=6,
            duration_ms=28_000,
        ),
        TourStep(
            id="same-cards-data-striped",
            title="Same two cards, data striped",
            script=L(
                novice=(
                    "Keep both cards and spread every file over all 22 "
                    "drives again, with requests arriving at either card. "
                    "Whichever card gets a request, half of it sits on the "
                    "other processor's drives. So 50 of the 100 gigabytes a "
                    "second cross between the processors: half, as with one "
                    "card. The second card needs the data arranged for it."
                ),
                standard=(
                    "The same hardware with the data striped over every "
                    "drive: each card pulls half of every request from the "
                    "other socket, so 50 of 100 GB/s cross UPI, the same 50% "
                    "as with one card. UPI's own capacity is not modelled."
                ),
                expert="Striped, 2 NICs: 50 of 100 GB/s cross, 50% as with one.",
            ),
            camera=whole_map(anatomy),
            region_ids=["ocp-a", "ocp-b", "upi", "cpu-0", "cpu-1", *drives],
            layer_reveal=_BOARD,
            trace_cursor=7,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-order-decides",
            title="The order and the placement decide",
            script=L(
                novice=(
                    "So choosing the parts also chooses the wiring: which "
                    "processor each part hangs off, and whether the lanes "
                    "add up. How much data crosses between processors also "
                    "depends on where the data is kept. The slot widths and "
                    "lane counts are Dell's and Intel's. The slot wiring is "
                    "a third party's copy. The drive wiring and the card "
                    "speed are the twin's guesses."
                ),
                standard=(
                    "The order fixes the lane map; data placement fixes the "
                    "UPI traffic. Slot widths and 88 lanes are Dell's and "
                    "Intel's; slot wiring is third-party; drive lanes, drive "
                    "placement and the NIC rate are the twin's."
                ),
                expert="Sourced: widths, 88 lanes. Third-party: slot wiring. Assumed: drives, NIC.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_CHASSIS,
            trace_cursor=8,
            duration_ms=22_000,
        ),
    ]

    return Tour(
        id="poweredge-r670-tour",
        title="An R670 order, lane by lane",
        intro=L(
            novice=(
                "A guided walk through one order for this server and one big "
                "read from its drives, narrated beat by beat. Sit back and "
                "watch, or pause and click anything to look closer."
            ),
            standard=(
                "A narrated walk from chassis to lane map to a remote read. "
                "Watch it play, or pause and explore; Resume tour brings the "
                "camera back."
            ),
            expert="Narrated lane-budget walk-through. Pause to explore.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: ServerAnatomy) -> TourResponse:
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
