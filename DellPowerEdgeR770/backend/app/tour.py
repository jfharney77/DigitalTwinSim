"""The narrated tour of the PowerEdge R770: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: seven beats
that move a camera across the 2U server, peel it from the parts reachable
from outside to the host processor module and, last, the processors and
memory on it, pin the power-on trace at the moments that carry the story, and
narrate each one. The frontend player owns the clock; nothing here knows
about time, IO or the web (AST-checked in ``tests/test_tour.py``, the same
rule as ``engine.py``).

The signature beat is ``trust-before-power``: the management card verifies
the host firmware while the host processor module draws nothing. Every claim
the scripts make is one the engine, the anatomy or ``tests/test_engine.py``
already makes; the trace index named in each beat is the step whose
description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model:

    0  what you reach without opening the lid: drives, power supplies, and
       the cards that slide in from the rear, the DC-SCM among them
    1  under the lid: the fans, the HPM's stem and the DC-SCI connector
    2  the processors and memory on the HPM
"""

from __future__ import annotations

from twinkit.tour import (
    TourChoice,
    TourQuestion,
    CameraTarget,
    Tour,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import NodeAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "trust-before-power"

_OUTSIDE = 0
_LID_OFF = 1
_ON_THE_HPM = 2

_PSUS = ["psu-1", "psu-2"]
_SCM = ["dc-scm", "dc-sci"]
_CPUS = ["cpu-1", "cpu-2"]
_DIMMS = ["dimm-a", "dimm-b", "dimm-c", "dimm-d"]
_FANS = [f"fan-{i}" for i in range(1, 7)]
_INVENTORY = [
    *_SCM, *_PSUS, "hpm-stem", "ocp-nic", "boss", "riser-1", "riser-2",
    "drive-bay", *_FANS,
]


def layer_map(anatomy: NodeAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"cpu", "memory"}:
            layers[region.id] = _ON_THE_HPM
        elif region.kind in {"cooling", "hpm", "connector"}:
            layers[region.id] = _LID_OFF
        else:
            layers[region.id] = _OUTSIDE
    return layers


def build_tour(anatomy: NodeAnatomy) -> Tour:
    """The R770 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="two-u-from-above",
            title="A familiar server, built differently",
            script=L(
                novice=(
                    "This is a Dell PowerEdge R770, seen from above with "
                    "the front on the left. It is the kind of server that "
                    "fills most data centers: two processors, lots of "
                    "memory, drives at the front. It replaces a model "
                    "called the R760 and looks much like it. The "
                    "difference is that this one is assembled from "
                    "separate parts with standard connectors between "
                    "them, where the older one put almost everything on "
                    "a single board. The power cords are out and nothing "
                    "is running."
                ),
                standard=(
                    "This is the Dell PowerEdge R770, seen from above "
                    "with the front on the left: a 2U server with two "
                    "Intel Xeon 6 processors and 32 memory slots, the "
                    "successor to the R760. It is Dell's first mainstream "
                    "server built to the Open Compute Project's DC-MHS "
                    "standard, which divides a server into modules with "
                    "published connectors. AC is absent and every counter "
                    "reads zero."
                ),
                expert=(
                    "R770, 2U 2S Xeon 6, top-down, front left. DC-MHS "
                    "construction. No AC."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="standby-wakes-one-card",
            title="Plugged in, and one card wakes",
            script=L(
                novice=(
                    "We lift the lid and plug in the power. The two power "
                    "supplies sit in the back corners. Each has a small "
                    "output that comes on as soon as it is plugged in, "
                    "and that small output feeds exactly one part: the "
                    "card between the supplies labelled DC-SCM. It is a "
                    "little computer whose job is to manage the server. "
                    "It gets a few watts. The processors, memory, drives "
                    "and fans get none. The figure is illustrative."
                ),
                standard=(
                    "With the lid off and AC applied, each supply's "
                    "standby output comes live while the main output "
                    "stays off. Standby power runs to the DC-SCI "
                    "connector and wakes the DC-SCM, the card that "
                    "carries iDRAC10, at about 8 W (illustrative). "
                    "Nothing else draws anything. In the R760 the "
                    "management controller was a chip on the "
                    "motherboard; here it is a card of its own."
                ),
                expert=(
                    "Standby rail live, main 12 V off. ~8 W "
                    "(illustrative) to the DC-SCM via DC-SCI. Host 0 W."
                ),
            ),
            camera=frame(*_PSUS, *_SCM),
            region_ids=[*_PSUS, *_SCM],
            layer_reveal=_LID_OFF,
            trace_cursor=1,
            duration_ms=26_000,
        ),
        TourStep(
            id="idrac-boots-alone",
            title="iDRAC10 starts on its own card",
            script=L(
                novice=(
                    "The management card now starts itself, the way a "
                    "phone does when you switch it on. It has its own "
                    "processor and memory, and its software is called "
                    "iDRAC10. Before running that software it checks the "
                    "software's digital signature against a key built "
                    "into its chip, so an altered copy would be refused. "
                    "That takes about a minute, an illustrative figure. "
                    "Until it is done, pressing the server's power button "
                    "does nothing."
                ),
                standard=(
                    "iDRAC10 boots on the DC-SCM. Dell describes a "
                    "Nuvoton Arbel chip with four cores and 2 GB of "
                    "memory, running software based on OpenBMC. It "
                    "starts from a hardware root of trust: each stage of "
                    "its own firmware is verified against a key anchored "
                    "in silicon before it runs. That takes about a minute "
                    "here (illustrative), and the server cannot be "
                    "powered on until it finishes."
                ),
                expert=(
                    "iDRAC10 (Nuvoton Arbel, 4 cores, 2 GB, "
                    "OpenBMC-based) boots from its RoT. ~60 s "
                    "(illustrative). No host power-on until up."
                ),
            ),
            camera=frame(*_SCM, pad=4.0),
            region_ids=_SCM,
            layer_reveal=_LID_OFF,
            trace_cursor=2,
            duration_ms=26_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer (spec 29).
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The management card has now checked its own "
                        "software. The main part of the server also has "
                        "start-up software, called the BIOS, and that "
                        "needs checking too. When do you think the BIOS "
                        "gets checked?"
                    ),
                    standard=(
                        "iDRAC10 has verified its own firmware. The "
                        "host's BIOS has to be verified as well. When "
                        "does that happen?"
                    ),
                    expert=(
                        "Host BIOS verification: at what point relative "
                        "to host power?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "After the server is switched on. The "
                            "processors start up and checking their own "
                            "BIOS is the first thing they do"
                        ),
                        standard=(
                            "After power-on: the host's processors start "
                            "and check their own BIOS as their first act"
                        ),
                        expert=(
                            "Post power-on, by the host itself"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "Before the main part of the server gets any "
                            "power. The management card does the "
                            "checking, because the BIOS is stored on that "
                            "card"
                        ),
                        standard=(
                            "Before any host rail is up: iDRAC10's root "
                            "of trust checks it, because the BIOS image "
                            "sits on the DC-SCM"
                        ),
                        expert=(
                            "Before host power, by the iDRAC10 root of "
                            "trust on the DC-SCM"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "Only when the BIOS is updated. On an "
                            "ordinary start nothing checks it, because "
                            "nothing has changed since last time"
                        ),
                        standard=(
                            "Only when the BIOS is updated; an ordinary "
                            "power-on does not re-check it"
                        ),
                        expert=(
                            "At update time only"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The main part of the server is still dark when "
                        "the checking happens. Dell says the management "
                        "card holds the BIOS as well as the management "
                        "computer, so the BIOS is on the management "
                        "card's side of the connector and can be checked "
                        "before the processor board has any power. The "
                        "processor board is drawing zero watts, and the "
                        "counter for watts drawn by a server that has not "
                        "been checked reads zero at every step. The part "
                        "that decides is not the part being started."
                    ),
                    standard=(
                        "With the host still dark, iDRAC10's root of "
                        "trust verifies the firmware the host is about to "
                        "run. Dell says the DC-SCM holds the BIOS as well "
                        "as the management controller, so the image sits "
                        "on this side of the DC-SCI connector, checkable "
                        "before any host rail is up. Host watts are zero. "
                        "The module that decides is not the module being "
                        "started."
                    ),
                    expert=(
                        "Host dark, BIOS on the DC-SCM side of the "
                        "DC-SCI, verified by iDRAC10's root of trust "
                        "before any host rail. Host watts zero."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Trust before power",
            script=L(
                novice=(
                    "Here is the moment the design exists for. The big "
                    "board will need startup software of its own. That "
                    "software is kept on the management card's side of "
                    "the connector, and the card now checks its "
                    "signature too. Look at what is lit: the card and the "
                    "connector, and nothing on the big board. The "
                    "processors are drawing zero watts and have not run "
                    "one instruction, and the first thing they will run "
                    "has already been checked by a different part. The "
                    "part that decides whether the server may start is "
                    "not the part being started."
                ),
                standard=(
                    "With the host still dark, iDRAC10's root of trust "
                    "verifies the firmware the host is about to run. "
                    "Dell says the DC-SCM holds the BIOS as well as the "
                    "management controller, so the image sits on this "
                    "side of the DC-SCI connector, checkable before any "
                    "host rail is up. Host watts are zero, and the "
                    "counter for watts drawn by an unverified host is "
                    "zero on every step of the trace. The module that "
                    "decides is not the module being started. The exact "
                    "order drawn is this twin's reading of Dell's design."
                ),
                expert=(
                    "RoT on the DC-SCM verifies the host BIOS, held on "
                    "the DC-SCM, with hostWatts 0. unverifiedHostWatts "
                    "0 throughout. Order is the twin's reading."
                ),
            ),
            camera=frame(*_SCM, "hpm-stem"),
            region_ids=_SCM,
            layer_reveal=_LID_OFF,
            trace_cursor=3,
            duration_ms=40_000,
        ),
        TourStep(
            id="modules-answer-by-name",
            title="Every module says what it is",
            script=L(
                novice=(
                    "Before it starts the big board, the management card "
                    "asks each part of the server what it is. Every "
                    "replaceable part carries a tiny chip with its name "
                    "and serial number, readable on the trickle of power "
                    "already present. Fifteen answer: the processor "
                    "board, the card itself, two power supplies, a "
                    "network card, the boot module, two riser boards, "
                    "the drive board and six fans. A server made of "
                    "separate parts has to find out what it is made of."
                ),
                standard=(
                    "iDRAC10 walks the management buses and identifies "
                    "every module from its FRU (field replaceable unit) "
                    "record, on standby power alone. The count goes from "
                    "0 to 15: the host processor module, the DC-SCM, two "
                    "supplies, the OCP NIC, the BOSS module, two risers, "
                    "the drive backplane and six fans. Host watts are "
                    "still zero. Finishing the inventory before power-on "
                    "is illustrative; Dell does not publish the order."
                ),
                expert=(
                    "FRU inventory on standby sidebands: 15 modules. "
                    "Host 0 W. Ordering illustrative."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=_INVENTORY,
            layer_reveal=_LID_OFF,
            trace_cursor=4,
            duration_ms=28_000,
        ),
        TourStep(
            id="memory-training",
            title="The long wait is still memory",
            script=L(
                novice=(
                    "Now the big board has power, and we look closer at "
                    "it: two processors, each flanked by memory. Their "
                    "first job is to tune the memory. Signals to each "
                    "memory module run so fast that the timing has to be "
                    "adjusted slot by slot, by sending test patterns and "
                    "checking they come back clean. With 32 slots this "
                    "is the longest wait in the start-up, about two "
                    "minutes here, an illustrative figure. Memory "
                    "channels are tuned at the same time, but the groups "
                    "of chips on one channel take turns, so a server "
                    "packed with memory waits longer. Building the "
                    "server from modules does not shorten it."
                ),
                standard=(
                    "The main rails are up and the host processor module "
                    "is working. Its first long job is DDR5 memory "
                    "training: for each of the 32 slots the firmware "
                    "sweeps timing and voltage and keeps the settings "
                    "that read back clean at up to 6,400 MT/s. It is the "
                    "longest stage in the trace, about two minutes here "
                    "(illustrative), as it was for the R760. Channels "
                    "train in parallel and the ranks on each take turns, "
                    "which is why big-memory servers boot slowly. Modularity "
                    "does not change it: processors and memory are one "
                    "module."
                ),
                expert=(
                    "Main rails up. DDR5 training, 32 slots, ~120 s "
                    "(illustrative): the longest stage, unchanged by "
                    "DC-MHS."
                ),
            ),
            camera=frame(*_CPUS, *_DIMMS),
            region_ids=[*_CPUS, *_DIMMS],
            layer_reveal=_ON_THE_HPM,
            trace_cursor=6,
            duration_ms=28_000,
        ),
        TourStep(
            id="a-server-of-modules",
            title="A server of modules",
            script=L(
                novice=(
                    "The lid goes back on and the server is running its "
                    "operating system, about five minutes after it was "
                    "plugged in, an illustrative figure. The management "
                    "card is still running on its own small supply and "
                    "will keep running if the main computer is shut "
                    "down. Fifteen parts were identified, and the big "
                    "board never drew power before its startup software "
                    "had been checked. Dell also builds this server with "
                    "its network ports at the front, using the same "
                    "processor board and the same management card."
                ),
                standard=(
                    "The operating system is up, about five minutes "
                    "after AC in this illustrative timeline. iDRAC10 "
                    "runs on, on standby power, and stays up when the "
                    "host goes down. The counters hold the argument: 15 "
                    "modules identified, and zero watts drawn by an "
                    "unverified host on any step. Dell builds this "
                    "server with rear I/O or with front, cold-aisle I/O, "
                    "from the same host processor module and the same "
                    "DC-SCM."
                ),
                expert=(
                    "OS up, ~t+300 s (illustrative). iDRAC10 on standby. "
                    "15 modules, 0 unverified host watts. Same HPM and "
                    "DC-SCM for rear and front I/O."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=9,
            duration_ms=28_000,
        ),
    ]

    return Tour(
        id="r770-tour",
        title="Inside an R770, as it wakes",
        intro=L(
            novice=(
                "A guided walk through the server as it starts up, narrated "
                "beat by beat. Sit back and watch, or pause and click anything "
                "to look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through the modular server while it powers "
                "on. Watch it play, or pause and explore; Resume tour brings "
                "the camera back."
            ),
            expert="Narrated R770 power-on. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: NodeAnatomy) -> TourResponse:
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
