"""The narrated tour of the Dell PowerEdge R7725xd: pure data.

The signature beat is ``drives-outrun-the-wire``: the network is full and the
drives are not. Layers: 0 the rear parts (supplies, slots, boot, iDRAC), 1 the
processors, memory, fans and other slots, 2 the two ends of the data's path, the drives and
the network cards.
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourStep,
    camera_around,
    whole_map,
)

from .anatomy import ANATOMY
from .leveling import L
from .models import ServerAnatomy

SIGNATURE_STEP_ID = "drives-outrun-the-wire"

_BAYS = [f"u2-bay-{i}" for i in range(24)]
_NICS = ["nic-1", "nic-2"]


def layer_map(anatomy: ServerAnatomy) -> dict[str, int]:
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind == "storage" or region.id in _NICS:
            layers[region.id] = 2
        elif region.kind in {"cpu", "dimm", "cooling", "riser"}:
            layers[region.id] = 1
        else:
            layers[region.id] = 0
    return layers


def build_tour(anatomy: ServerAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-server-made-to-hold-data",
            title="A server made to hold data",
            script=L(
                novice=(
                    "This is the Dell PowerEdge R7725xd, a server built to "
                    "hold data. We are looking at a map, not a photograph. "
                    "Along the bottom, which is the front of the server, is a "
                    "row of 24 drives. Behind them are fans, then two "
                    "processors with their memory, and at the back the network "
                    "cards that send data to other computers. Nothing is being "
                    "asked of it yet."
                ),
                standard=(
                    "The PowerEdge R7725xd, drawn as a block map. The front "
                    "row is 24 U.2 Gen5 NVMe drives, with the fans directly "
                    "behind them. Then two AMD EPYC 9005 processors and 24 "
                    "DIMM slots, and at the rear two 400 GbE cards. There is "
                    "no RAID controller: the drives belong to the software."
                ),
                expert="24x U.2 front, fans, 2x EPYC 9005, 2x 400 GbE rear. No PERC.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=0,
            trace_cursor=0,
            duration_ms=27_000,
        ),
        TourStep(
            id="twenty-four-drives",
            title="Twenty-four drives in one row",
            script=L(
                novice=(
                    "Each of these drives can hand over about 14 gigabytes "
                    "every second. There are 24 of them, so together they "
                    "could hand over 336 gigabytes every second. That is "
                    "roughly the contents of a laptop's whole drive, every few "
                    "seconds. Keep that number in mind. Clients have just "
                    "started asking for data, and the drives are barely "
                    "working."
                ),
                standard=(
                    "At the drives' rated 14 GB/s each, the row can read 336 "
                    "GB/s; their x4 links could carry 378. The 14 GB/s is the "
                    "rating of the drive in StorageReview's unit, not a figure "
                    "Dell publishes for this server. A 60 GB/s burst has "
                    "started and uses a fraction of it."
                ),
                expert="Drive side 336 GB/s, links 378; 60 GB/s offered.",
            ),
            camera=frame("fans", *_BAYS),
            region_ids=_BAYS,
            layer_reveal=1,
            trace_cursor=1,
            duration_ms=27_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The other computers are about to ask for 150 "
                        "gigabytes a second. The drives could read 336. How "
                        "much do you think the server will send?"
                    ),
                    standard="Demand is about to reach 150 GB/s with 336 GB/s of drives. What does the node serve?",
                    expert="150 GB/s offered, 336 of flash. Served?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice="All 150 gigabytes a second, since the drives are fast enough",
                        standard="150 GB/s: the drives have it to spare",
                        expert="150",
                    )),
                    TourChoice(text=L(
                        novice="All 336 gigabytes a second, because the server reads ahead",
                        standard="336 GB/s: the drives run flat out",
                        expert="336",
                    )),
                    TourChoice(correct=True, text=L(
                        novice="Only 100 gigabytes a second, because that is what the network cards carry",
                        standard="100 GB/s: 800 GbE is the limit",
                        expert="100, wire-bound",
                    )),
                ],
                explanation=L(
                    novice=(
                        "The two network cards carry 100 gigabytes a second "
                        "between them. It makes no difference how fast the "
                        "drives are beyond that."
                    ),
                    standard=(
                        "800 gigabits a second is 100 GB/s. The node serves "
                        "that and no more, with drive bandwidth to spare."
                    ),
                    expert="800 GbE = 100 GB/s; 236 GB/s of headroom.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The drives outrun the wire",
            script=L(
                novice=(
                    "This is the one idea of this server. The network cards at "
                    "the back are full: 100 gigabytes a second. The drives at "
                    "the front are doing less than a third of what they can. "
                    "The narrow part is the network, not the storage. Buying "
                    "faster drives would change nothing for the people reading "
                    "data. Divide what the drives can do by what the network "
                    "can carry and you get about three and a third."
                ),
                standard=(
                    "The wire is full and the drives are not. Demand is 150 "
                    "GB/s, the node serves 100, and the drives are under a "
                    "third busy. Drive side over wire is 336 over 100: 3.36. "
                    "It stays above 3 for any drive faster than 12.5 GB/s. For "
                    "a storage node the binding constraint is the network."
                ),
                expert="Wire-bound: ratio 3.36, above 3 for drives over 12.5 GB/s.",
            ),
            camera=whole_map(anatomy),
            region_ids=_NICS + _BAYS,
            layer_reveal=1,
            trace_cursor=2,
            duration_ms=32_000,
        ),
        TourStep(
            id="lanes-that-do-not-add-up",
            title="Lanes that do not add up",
            script=L(
                novice=(
                    "An honest gap. Each drive and each card needs its own "
                    "lanes into the processors. Add them up and you get 176. "
                    "Dell's guide says up to 128. A reviewer who had the "
                    "machine says there are 160, and counts one card slot "
                    "fewer. We do not know the answer, so the wiring between "
                    "the drives and the processors is drawn only as a dashed "
                    "question."
                ),
                standard=(
                    "Twenty-four x4 drives are 96 lanes and five x16 slots are "
                    "80, so 176 are asked for against the guide's \"up to "
                    "128\". StorageReview describes 160 lanes and four slots. "
                    "The twin records the readings and adopts none, and draws "
                    "no topology."
                ),
                expert="176 asked, \"up to 128\" offered, review says 160. Undrawn.",
            ),
            camera=frame("epyc-cpu1", "epyc-cpu2", "pcie-slots", *_BAYS),
            region_ids=["epyc-cpu1", "epyc-cpu2", "pcie-slots"],
            layer_reveal=1,
            trace_cursor=2,
            duration_ms=30_000,
        ),
        TourStep(
            id="one-drive-fails",
            title="One drive fails, and nobody notices",
            script=L(
                novice=(
                    "One drive breaks; it is now drawn with a broken outline. "
                    "The other 23 are still more than three times faster than "
                    "the network, so data keeps flowing at full speed. When "
                    "someone asks for data that was on the broken drive, the "
                    "server works it out from pieces on other drives. That "
                    "takes extra reading, which it can easily afford."
                ),
                standard=(
                    "A drive fails. The remaining 23 read up to 322 GB/s, "
                    "still 3.22 times the wire. Clients keep their 100 GB/s. "
                    "Reads of the missing data are computed from eight other "
                    "drives, about 29 GB/s of extra reads."
                ),
                expert="23 drives, 322 GB/s; degraded reads +29 GB/s; client flat.",
            ),
            camera=frame("fans", *_BAYS),
            region_ids=["u2-bay-13"],
            layer_reveal=1,
            trace_cursor=3,
            duration_ms=27_000,
        ),
        TourStep(
            id="rebuild-inside-the-box",
            title="The rebuild stays inside the box",
            script=L(
                novice=(
                    "Now the server remakes the lost data. To remake one byte "
                    "it has to read eight, from other drives. That is a lot of "
                    "reading, and it all happens inside the server, using the "
                    "speed the network could never have carried. The network "
                    "carries exactly what it did before. If instead the data "
                    "had to come back from another server, it would have to "
                    "come over the network, and readers would get less."
                ),
                standard=(
                    "The local rebuild takes the headroom: the drives read "
                    "everything they can, eight bytes for each byte rebuilt, "
                    "and nothing is added to the wire. A network rebuild at 25 "
                    "GB/s would take that from the clients exactly, and finish "
                    "in about the same time."
                ),
                expert="Local rebuild: 0 GB/s on the wire. Network at 25 costs clients 25.",
            ),
            camera=frame("epyc-cpu1", "epyc-cpu2", *_BAYS),
            region_ids=["epyc-cpu1", "epyc-cpu2"],
            layer_reveal=1,
            trace_cursor=4,
            duration_ms=33_000,
        ),
        TourStep(
            id="whole-again",
            title="Whole again, and still wire-bound",
            script=L(
                novice=(
                    "All the data is safe again on the 23 good drives. The "
                    "server is as fast for its readers as it ever was, because "
                    "the drives were never the narrow part. Someone can swap "
                    "the broken drive when convenient."
                ),
                standard=(
                    "Protection is restored across 23 drives and the node "
                    "serves 100 GB/s as before. The failed drive can wait for "
                    "a scheduled visit."
                ),
                expert="Restored on 23; 100 GB/s; swap at leisure.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=0,
            trace_cursor=5,
            duration_ms=24_000,
        ),
    ]
    return Tour(
        id="poweredge-r7725xd",
        title="The drives outrun the wire",
        intro=L(
            standard=(
                "Seven short beats on one storage server: its drives, the "
                "network that holds it back, and what the spare drive "
                "bandwidth is for."
            ),
            novice=(
                "A short guided look at a storage server: why its network, not "
                "its drives, sets its speed, and what happens when a drive breaks."
            ),
            expert="Wire-bound storage node, lane gap, drive rebuild.",
        ),
        steps=steps,
    )


TOUR_RESPONSE = TourResponse(
    tour=build_tour(ANATOMY),
    layers=layer_map(ANATOMY),
    map_width=ANATOMY.width,
    map_height=ANATOMY.height,
)
