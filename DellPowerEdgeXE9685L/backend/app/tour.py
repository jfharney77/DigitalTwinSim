"""The narrated tour of the PowerEdge XE9685L: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats
that move a camera across the 4U server, peel it from the parts reachable
from outside to the coolant bands and, last, the parts under cold plates,
pin the power-on trace at the moments that carry the story, and narrate each
one. The frontend player owns the clock; nothing here knows about time, IO
or the web (AST-checked in ``tests/test_tour.py``, the same rule as
``engine.py``).

The signature beat is ``seventy-liquid-thirty-air``: at full load the heat
ledger settles at the 70% liquid capture Dell states, and the 30% that is
left is still there. Every claim the scripts make is one the engine, the
anatomy or ``tests/test_engine.py`` already makes; the trace index named in
each beat is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model:

    0  what you reach from outside: drives, fans, PCIe cards, power
       supplies, iDRAC
    1  under the lid: the coolant supply and return, memory, regulators
    2  under the cold plates: eight GPUs, two processors, NVLink switches
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourPhoto,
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
SIGNATURE_STEP_ID = "seventy-liquid-thirty-air"

_OUTSIDE = 0
_LID_OFF = 1
_COLD_PLATES = 2

_GPUS = [f"gpu-g{i}" for i in range(1, 9)]
_NICS = [f"nic-g{i}" for i in range(1, 9)]
_CPUS = ["cpu-1", "cpu-2"]
_FANS = ["fans-cpu", "fans-gpu"]
_COOLANT = ["coolant-supply", "coolant-return"]
#: Everything the ledger sends to liquid, plus the bands that carry it away.
_LIQUID_SIDE = [*_COOLANT, *_CPUS, *_GPUS, "nvswitch"]
#: The air-side heat sources lit in the beat after the signature.
_AIR_SIDE = [*_FANS, "nvme-bay", "memory", "vr-pcie", "psu-bank", *_NICS, "extra-slots"]


def layer_map(anatomy: ServerAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"gpu", "cpu", "nvswitch"}:
            layers[region.id] = _COLD_PLATES
        elif region.kind in {"coolant", "memory", "board"}:
            layers[region.id] = _LID_OFF
        else:
            layers[region.id] = _OUTSIDE
    return layers


#: What each tour photo shows, as region ids: a step may show a photo only
#: while it lights at least one of them (checked in ``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, tuple[str, ...]] = {
    "hgx-b200-board": ("gpu-g1", "gpu-g2", "gpu-g3", "gpu-g4", "gpu-g5", "gpu-g6", "gpu-g7", "gpu-g8", "nvswitch"),
}


def _photos() -> list[TourPhoto]:
    """Licensed photographs, locked in ``photos.lock.json``; the strings are
    literals copied from ``scripts/fetch_images.py --show`` (docs/IMAGE_PIPELINE.md)."""
    return [
        TourPhoto(
            id="hgx-b200-board",
            url="/photos/hgx-b200-board-1600.webp",
            caption="An NVIDIA HGX B200 eight-GPU baseboard on a display table, in its air-cooled form with tall heatsinks. The XE9685L takes this class of baseboard with liquid cold plates where the heatsinks are; this is not a photo of the Dell server.",
            credit="Pokiiri · CC BY-SA 4.0 · Wikimedia Commons",
        ),
    ]


def build_tour(anatomy: ServerAnatomy) -> Tour:
    """The XE9685L tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="four-u-from-above",
            title="Eight GPUs in four rack units",
            script=L(
                novice=(
                    "This is a Dell PowerEdge XE9685L, a server built for "
                    "artificial intelligence, drawn from above with the "
                    "front on the left. It holds eight graphics processors, "
                    "each able to use about as much power as a small space "
                    "heater, yet it is only four rack units tall and fits "
                    "the ordinary racks most data centers already have. "
                    "That is possible because liquid is piped onto its "
                    "hottest chips. It still has fans, though, and this "
                    "tour is about why. For now it is connected and dark."
                ),
                standard=(
                    "This is the Dell PowerEdge XE9685L, drawn from above "
                    "with the front on the left: an eight-GPU NVIDIA HGX "
                    "board and two AMD EPYC processors in 4U, for the "
                    "standard 19-inch IR5000 rack. The air-cooled XE9680 "
                    "needs 6U for the same eight GPUs. Cold plates make the "
                    "difference, and Dell says they capture 70% of the "
                    "heat. This tour follows the other 30% as well. The "
                    "server is racked, hosed and dark."
                ),
                expert=(
                    "XE9685L, 4U DLC, 19-inch IR5000. 8x HGX GPU, 2x EPYC "
                    "9005. Dell: 70% liquid capture. Racked, dark."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="liquid-before-silicon",
            title="Liquid before silicon",
            script=L(
                novice=(
                    "We lift the lid. Two blue bands run across the "
                    "machine: liquid comes in along the top one, passes "
                    "through metal plates pressed onto the hottest chips, "
                    "and leaves along the bottom one. Before any of the AI "
                    "chips may receive power, the rack checks that this "
                    "liquid is really flowing and that nothing leaks. A "
                    "chip this hungry would overheat in moments without "
                    "it. Remember the space between the two bands. "
                    "Everything inside it is cooled by liquid, and "
                    "everything outside it is not."
                ),
                standard=(
                    "With the lid off, the coolant supply runs along the "
                    "top and the return along the bottom. The first step of "
                    "power-on is not electrical: the rack verifies flow "
                    "through the cold plates, about 20 litres per minute "
                    "here (illustrative; Dell publishes no figure), and the "
                    "leak sensors report dry, before a GPU draws a watt. "
                    "The space between the two bands is the loop's reach. "
                    "What is drawn inside it has a cold plate, and what is "
                    "drawn outside it does not."
                ),
                expert=(
                    "Supply top, return bottom. Flow verified (~20 L/min, "
                    "illustrative), leak-dry, before the first GPU watt. "
                    "Between the bands: cold-plated."
                ),
            ),
            camera=frame(*_COOLANT, pad=0.0),
            region_ids=_COOLANT,
            layer_reveal=_LID_OFF,
            trace_cursor=1,
            duration_ms=26_000,
        ),
        TourStep(
            id="fans-in-a-liquid-server",
            title="The host boots, and the fans start",
            script=L(
                novice=(
                    "Power arrives and the ordinary computer inside starts "
                    "first: two AMD EPYC processors. They sit between the "
                    "blue bands, under liquid plates. At the same moment "
                    "the twelve fans at the front begin to turn, and they "
                    "will not stop while the machine is on. The memory, "
                    "the drives and the power circuits have no liquid "
                    "plates, so they need moving air. Right now the "
                    "machine uses about a thousand watts, and the fans "
                    "are handling 700 of them. With only this much "
                    "running, the liquid-cooled server is mostly air "
                    "cooled."
                ),
                standard=(
                    "Standby power wakes the iDRAC9, then the two EPYC "
                    "9005 processors run POST (power-on self-test). They "
                    "are cold-plated, so their 300 W goes to liquid. The "
                    "twelve fans start too, six per tray, and stay on for "
                    "the rest of the trace: the DIMMs, drives, regulators "
                    "and supplies have no plates. At about 1 kW the ledger "
                    "reads 300 W liquid and 700 W air, a liquid share of "
                    "30%. The fanless XE8812 twin has no such step."
                ),
                expert=(
                    "iDRAC9, dual EPYC POST, 12 fans on. ~1 kW: 300 "
                    "liquid, 700 air, 30% share."
                ),
            ),
            camera=frame(*_FANS, *_CPUS),
            region_ids=[*_FANS, *_CPUS],
            layer_reveal=_COLD_PLATES,
            trace_cursor=3,
            duration_ms=26_000,
        ),
        TourStep(
            id="eight-gpus-wake",
            photo_id="hgx-b200-board",
            title="Eight GPUs wake under their cold plates",
            script=L(
                novice=(
                    "Now the eight AI chips, drawn in two rows of four. "
                    "They wake together, and this is the slowest step of "
                    "the start-up, so the timeline lingers. Each tunes its "
                    "stack of fast memory, 180 gigabytes per chip. They "
                    "are awake but idle, using about a quarter of their "
                    "full power. Every one has a liquid plate, so nearly "
                    "all the new heat goes into the liquid, and its share "
                    "of the total jumps from 30% to about 66%."
                ),
                standard=(
                    "The eight GPUs of the HGX board, drawn four by two "
                    "between the coolant bands. They come out of reset in "
                    "lockstep and train their HBM, 180 GB each on the B200 "
                    "board, the longest stage in the trace. Idle at about "
                    "250 W each, they move the ledger: liquid goes from "
                    "300 W to 2,500 W, air from 700 W to 1,300 W, and the "
                    "liquid share from 30% to about 66% (illustrative)."
                ),
                expert=(
                    "8x GPU reset, HBM train, max dwell. 3.8 kW: 2,500 "
                    "liquid, 1,300 air, 65.8%."
                ),
            ),
            camera=frame(*_GPUS),
            region_ids=_GPUS,
            layer_reveal=_COLD_PLATES,
            trace_cursor=4,
            duration_ms=26_000,
        ),
        TourStep(
            id="nvlink-stops-at-eight",
            title="One NVLink domain of eight",
            script=L(
                novice=(
                    "The strip at the right of the chips holds switch "
                    "chips. Through them, each of the eight AI chips gets "
                    "a fast private connection to every other, and "
                    "software can treat the eight almost as one. The "
                    "counter goes from zero to eight in a single move. It "
                    "stops at eight: the group does not reach the next "
                    "server. The switch chips get hot too, and Dell gives "
                    "them their own liquid plate, which is why the strip "
                    "sits between the blue bands."
                ),
                standard=(
                    "The strip beside the GPU field is the NVLink switch "
                    "complex. NVSwitch fuses the eight GPUs into one "
                    "domain, 0 to 8 in one step, and as the XE9680 twin "
                    "argues, the domain stops at the chassis wall. Dell's "
                    "technical guide gives these switches their own "
                    "cold-plate loop, so they are drawn inside the bands "
                    "and their heat is liquid heat. The share rises to "
                    "about 68%."
                ),
                expert=(
                    "NVSwitch fuse, gpusInDomain 0 to 8, chassis-bounded. "
                    "Switches cold-plated. Share 68.2%."
                ),
            ),
            camera=frame(*_GPUS, "nvswitch"),
            region_ids=[*_GPUS, "nvswitch"],
            layer_reveal=_COLD_PLATES,
            trace_cursor=5,
            duration_ms=24_000,
        ),
        TourStep(
            id="nics-are-air-cooled",
            title="Eight NICs join, and the liquid share falls",
            script=L(
                novice=(
                    "At the back are twelve slots for expansion cards. "
                    "Eight hold network cards, one for each AI chip, and "
                    "they now connect to the data center's network. Watch "
                    "the heat counters when they do. The liquid's share "
                    "goes down, from about 68% to about 62%. Network cards "
                    "and the laser modules plugged into them get warm, and "
                    "none of them has a liquid plate. They sit outside the "
                    "blue bands, so every watt they use becomes hot air."
                ),
                standard=(
                    "At the rear, twelve PCIe Gen5 slots: this twin gives "
                    "eight to one NIC per GPU and leaves four for storage "
                    "or DPUs. The eight NICs train to the leaf switch. "
                    "They and their optics have no cold plates, so the "
                    "roughly 450 W this step adds is all air heat, and the "
                    "liquid share falls from about 68% to about 62%. "
                    "Bringing more hardware up does not always put more "
                    "heat in the loop."
                ),
                expert=(
                    "8 NICs up, 1:1; 12 slots, 4 spare. +450 W air only. "
                    "Share falls to 61.7%."
                ),
            ),
            camera=frame(*_NICS, "extra-slots"),
            region_ids=[*_NICS, "extra-slots"],
            layer_reveal=_COLD_PLATES,
            trace_cursor=6,
            duration_ms=24_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Switching on the network cards added heat only to "
                        "the air, so the share of the server's heat "
                        "carried away by liquid just fell to about 62%. "
                        "Now a job arrives and every one of the eight GPUs "
                        "goes to its full 1,000 watts. What do you think "
                        "happens to the liquid's share?"
                    ),
                    standard=(
                        "The liquid share has just fallen to about 62%. A "
                        "job now takes each GPU to 1,000 W. Where does the "
                        "share go?"
                    ),
                    expert=(
                        "With the liquid share at about 62%, the GPUs go "
                        "to 1,000 W each. Then?"
                    ),
                ),
                choices=[
                    TourChoice(
                        text=L(
                            novice=(
                                "It falls further. A server working harder "
                                "gets hotter everywhere, and the fans have "
                                "to take more of the load."
                            ),
                            standard=(
                                "It falls further: more load means more "
                                "heat for the fans to carry."
                            ),
                            expert=(
                                "Falls: more air heat."
                            ),
                        ),
                    ),
                    TourChoice(
                        correct=True,
                        text=L(
                            novice=(
                                "It rises to about 70%. The GPUs sit under "
                                "cold plates, so nearly all of the new "
                                "heat goes into the liquid."
                            ),
                            standard=(
                                "It rises to about 70%: the GPUs are "
                                "cold-plated, so the added heat goes to "
                                "the loop."
                            ),
                            expert=(
                                "Rises to about 70%."
                            ),
                        ),
                    ),
                    TourChoice(
                        text=L(
                            novice=(
                                "It goes to 100%. Once the GPUs are at "
                                "full power they are the only heat that "
                                "matters, and they are cooled by liquid."
                            ),
                            standard=(
                                "It reaches 100%: at full load the GPUs "
                                "are all the heat that counts."
                            ),
                            expert=(
                                "Reaches 100%."
                            ),
                        ),
                    ),
                ],
                explanation=L(
                    novice=(
                        "The eight GPUs, the two processors and the chips "
                        "that link the GPUs all sit under cold plates. At "
                        "full load they send 9,100 watts into the liquid, "
                        "out of the 12,980 watts the server uses in this "
                        "illustration. That is 70.1%, next to the 70% that "
                        "Dell's specification sheet states. The other "
                        "3,880 watts still leaves as hot air, from the "
                        "parts that have no cold plate. The liquid and air "
                        "amounts add up exactly to what the server uses, "
                        "on every step."
                    ),
                    standard=(
                        "Everything between the coolant bands, the eight "
                        "GPUs, two processors and NVLink switches, sends "
                        "9,100 W into the loop at full load. That is 70.1% "
                        "of the 12,980 W draw, against the 70% capture "
                        "Dell's spec sheet states. The other 3,880 W "
                        "leaves in air. Liquid plus air equals the draw on "
                        "every step of the trace, exactly."
                    ),
                    expert=(
                        "9,100 W of 12,980 W goes to the loop: 70.1% "
                        "against Dell's stated 70%. 3,880 W stays in air; "
                        "liquid plus air equals the draw exactly."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Full load: seventy percent liquid, thirty percent air",
            script=L(
                novice=(
                    "The work arrives and all eight AI chips run flat out. "
                    "The server now uses about thirteen kilowatts. The lit "
                    "parts are the ones between the blue bands: eight AI "
                    "chips, two processors and the switch chips. Together "
                    "they give 9,100 watts to the liquid. That is 70% of "
                    "everything the server uses, which is the share Dell "
                    "states for this machine. The remaining 3,880 watts, "
                    "30%, comes from everything outside the bands and "
                    "leaves as hot air. The two piles always add up to "
                    "the total, with nothing missing."
                ),
                standard=(
                    "A job arrives and each GPU goes to 1,000 W. The "
                    "server draws 12,980 W in this illustrative trace. The "
                    "lit regions are everything between the coolant bands, "
                    "the eight GPUs, two processors and NVLink switches, "
                    "and they send 9,100 W into the loop. That is 70.1% "
                    "of the draw, against the 70% capture Dell's spec "
                    "sheet states. The other 3,880 W leaves in air. Liquid "
                    "plus air equals the draw on every step of the trace, "
                    "exactly; the watts are the twin's, the split is "
                    "Dell's."
                ),
                expert=(
                    "Full load 12,980 W: 9,100 liquid, 3,880 air. 70.1% "
                    "vs Dell's 70%. liquid + air == draw, every step."
                ),
            ),
            camera=frame(*_LIQUID_SIDE, pad=1.0),
            region_ids=_LIQUID_SIDE,
            layer_reveal=_COLD_PLATES,
            trace_cursor=7,
            duration_ms=30_000,
        ),
        TourStep(
            id="the-air-that-remains",
            title="The thirty percent that still needs fans",
            script=L(
                novice=(
                    "Now the other pile. Lit here is everything outside "
                    "the blue bands: the memory, the power circuits, the "
                    "network cards, the drives, the power supplies, and "
                    "the fans themselves, whose motors also make heat. "
                    "None of these has a liquid plate. Together they put "
                    "3,880 watts into the air, with the fans running at "
                    "about 80%. This is why the machine is not fanless. A "
                    "different Dell system in this collection, the "
                    "XE8812, puts liquid on every part and has no fans at "
                    "all. This one keeps ordinary air-cooled parts and an "
                    "ordinary rack."
                ),
                standard=(
                    "The air side, lit: 24 DIMMs, the regulators and PCIe "
                    "switches, twelve PCIe cards, eight drives, the power "
                    "supplies' conversion loss, and the twelve fans' own "
                    "motor power. None has a cold plate, and together they "
                    "release 3,880 W into air at about 80% fan duty "
                    "(illustrative). The XE8812 twin removes this term by "
                    "putting every heat source on a cold-plate branch. The "
                    "XE9685L keeps standard air-cooled parts in a standard "
                    "rack and keeps the fans."
                ),
                expert=(
                    "Air side: DIMMs, VRs, PCIe, drives, PSU loss, fan "
                    "power. 3,880 W, fans ~80%. XE8812 zeroes this term."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=_AIR_SIDE,
            layer_reveal=_COLD_PLATES,
            trace_cursor=7,
            duration_ms=28_000,
        ),
        TourStep(
            id="twelve-in-a-rack",
            title="Twelve of these in one rack",
            script=L(
                novice=(
                    "Close the lid and step back to the rack. Dell says "
                    "96 of these AI chips fit in one rack, which is twelve "
                    "servers stacked. Twelve times the liquid pile is "
                    "about 109 kilowatts, carried away in pipes. Twelve "
                    "times the air pile is about 47 kilowatts of hot air "
                    "from a single rack, several times what an ordinary "
                    "rack of servers gives off. So a rack like this "
                    "usually gets a cooled back door to catch that air. "
                    "The liquid is what makes the rack possible, and the "
                    "air still has to be planned for."
                ),
                standard=(
                    "Back out to the rack. Dell quotes up to 96 GPUs per "
                    "IR5000, which is twelve of these servers and 48 rack "
                    "units; the same 48U holds eight air-cooled 6U "
                    "servers, 64 GPUs. Twelve liquid shares are about "
                    "109 kW. Twelve air shares are about 47 kW in one "
                    "19-inch rack, which is why such a rack is usually "
                    "paired with a rear-door heat exchanger. These rack "
                    "figures are this twin's arithmetic on illustrative "
                    "watts; the 96 and the 70% are Dell's."
                ),
                expert=(
                    "x12: 96 GPUs, 48U, ~109 kW liquid, ~47 kW air "
                    "(illustrative). Air share needs an RDHx."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=7,
            duration_ms=28_000,
        ),
    ]

    return Tour(
        id="xe9685l-tour",
        title="Inside an XE9685L, as it wakes",
        intro=L(
            novice=(
                "A guided walk through the server as it starts up, narrated "
                "beat by beat, following where its heat goes. Sit back and "
                "watch, or pause and click anything to look closer; the "
                "tour waits for you."
            ),
            standard=(
                "A narrated walk through the 8-GPU server while it powers "
                "on, with the heat ledger in view. Watch it play, or pause "
                "and explore; Resume tour brings the camera back."
            ),
            expert="Narrated power-on walk-through with the heat ledger. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=_photos(),
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: ServerAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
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
