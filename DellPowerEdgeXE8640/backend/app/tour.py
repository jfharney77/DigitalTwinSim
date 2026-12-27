"""The narrated tour of the PowerEdge XE8640: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that move a camera across the 4U chassis from the front (left) to the rear,
lift the lid and then show the loops, pin the power-on trace at the moments
that carry the story, and narrate each one. The frontend player owns the
clock; nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``liquid-inside-air-out``: at full load the loops carry
the GPUs' heat to the radiator and every watt then leaves as air. Each claim
a script makes is one the engine, the anatomy or ``tests/test_engine.py``
already makes.

Layers (region id -> layer):

    0  what you reach from outside, and the pipe that is not there
    1  under the lid: radiator, fans, GPUs, processors, memory
    2  the loop pumps
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourPhoto,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .engine import GPU_REGIONS, PUMP_REGIONS
from .leveling import L
from .models import ServerAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "liquid-inside-air-out"

_OUTSIDE = 0
_LID_OFF = 1
_LOOPS = 2

_UNDER_LID = {"radiator", "fan", "gpu", "compute", "memory"}
_FANS = ["front-fans", "mid-fans"]


def layer_map(anatomy: ServerAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind == "pump":
            layers[region.id] = _LOOPS
        elif region.kind in _UNDER_LID:
            layers[region.id] = _LID_OFF
        else:
            layers[region.id] = _OUTSIDE
    return layers


#: No photographs: none with a licence for reuse was fetched.
PHOTO_REGIONS: dict[str, tuple[str, ...]] = {}


def _photos() -> list[TourPhoto]:
    return []


def build_tour(anatomy: ServerAnatomy) -> Tour:
    """The XE8640 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="four-u-from-above",
            title="Sold with liquid cooling, installed like air",
            script=L(
                novice=(
                    "This is a Dell PowerEdge XE8640, a server with four large "
                    "chips for artificial intelligence. We look down on it "
                    "from above, with the front on the left and the back on "
                    "the right. It is described as liquid cooled, yet it needs "
                    "no water pipes. By the end of this tour you will see how "
                    "both can be true. Right now it is plugged in and dark."
                ),
                standard=(
                    "This is the Dell PowerEdge XE8640 from above, front on "
                    "the left: 4U, two Xeons and four H100 GPUs. Dell calls "
                    "its cooling liquid-assisted air cooling and says no "
                    "facility water is required. Hold on to both halves of "
                    "that. It is racked, cabled and dark."
                ),
                expert="XE8640, top-down, front left. 4 x H100, LAAC, no facility water. Dark.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="cooling-starts-first",
            title="Fans and radiator before the hot chips",
            script=L(
                novice=(
                    "We lift the lid. Behind the drives at the front stands a "
                    "radiator, like the one in a car, and fans that pull air "
                    "through it. A second row of fans sits further back. They "
                    "start before the graphics chips get any power, because a "
                    "chip this hot must never run without its cooling."
                ),
                standard=(
                    "Lid off. Behind the drive bay is the radiator, then the "
                    "front fans that pull air through it, and further back the "
                    "mid-tray fans. The fans and loop pumps start before the "
                    "GPUs are powered. That gate is how this twin models the "
                    "sequence; Dell does not publish one."
                ),
                expert="Radiator, front and mid fans. Cooling up before GPU release (modeled).",
            ),
            camera=frame("drive-bay", "radiator", "front-fans"),
            region_ids=["drive-bay", "radiator", *_FANS],
            layer_reveal=_LID_OFF,
            trace_cursor=2,
            duration_ms=24_000,
        ),
        TourStep(
            id="host-boots-first",
            title="Two processors, cooled by air alone",
            script=L(
                novice=(
                    "At the back of the middle section sit two ordinary main "
                    "processors and their memory. They start up first, like "
                    "any server. No liquid touches them: the fans' air cools "
                    "them directly, so their heat goes straight into the air."
                ),
                standard=(
                    "The two Xeons and their 32 DDR5 slots boot first. They "
                    "have no cold plate: air cools them, so their heat, up to "
                    "350 W each, joins the air stream with no detour."
                ),
                expert="Host POST. CPUs air-cooled, up to 350 W each.",
            ),
            camera=frame("host-cpus", "dimms", pad=6),
            region_ids=["host-cpus", "dimms"],
            layer_reveal=_LID_OFF,
            trace_cursor=3,
            duration_ms=22_000,
        ),
        TourStep(
            id="four-gpus-direct",
            title="Four GPUs, each wired to the other three",
            script=L(
                novice=(
                    "Now the four graphics chips wake. Fast links called "
                    "NVLink run straight from each chip to each of the other "
                    "three, so they need no switch chip in between. A server "
                    "with eight of these chips does need switch chips."
                ),
                standard=(
                    "The HGX board's four H100s enumerate. NVIDIA describes "
                    "the four-GPU board as point-to-point NVLink with no "
                    "NVSwitch, 300 GB/s in both directions together between "
                    "any two. The eight-GPU XE9680 needs switches."
                ),
                expert="4 x H100 direct NVLink, 300 GB/s per pair bidir; no NVSwitch.",
            ),
            camera=frame(*GPU_REGIONS),
            region_ids=list(GPU_REGIONS),
            layer_reveal=_LID_OFF,
            trace_cursor=4,
            duration_ms=24_000,
        ),
        TourStep(
            id="loops-and-pumps",
            title="Sealed loops, pumps and a radiator",
            script=L(
                novice=(
                    "A job starts and each chip climbs to 700 watts. Liquid "
                    "in sealed loops picks the heat up from the chips and "
                    "pumps push it to the radiator. We draw one pump for each "
                    "chip, but that is our guess. If one pump stops, Dell says "
                    "the fans go to full and the server carries on. If a "
                    "second stops, it turns itself off."
                ),
                standard=(
                    "Under load each H100 draws 700 W and its closed loop "
                    "carries that heat to the radiator. One pump per GPU is "
                    "this twin's assumption. Dell's manual says one failed "
                    "pump sends all fans to full, and a second shuts the "
                    "server down."
                ),
                expert="Loops to radiator; pump count assumed. 1 failed: fans full; 2: off.",
            ),
            camera=frame("radiator", *GPU_REGIONS, *PUMP_REGIONS),
            region_ids=["radiator", *GPU_REGIONS, *PUMP_REGIONS],
            layer_reveal=_LOOPS,
            trace_cursor=5,
            question=TourQuestion(
                prompt=L(
                    novice="The server is about to run flat out, using about 4,850 watts. Liquid carries 2,800 of those watts off the graphics chips. How much heat do you think the room's air conditioning has to remove?",
                    standard="At full load the server draws about 4,850 W and the liquid loops carry 2,800 W of it. How much heat does the room have to remove as air?",
                    expert="~4,850 W in, 2,800 W in the loops. Heat to room air?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice="About 2,050 watts, because the liquid has already taken care of the rest",
                        standard="About 2,050 W: the liquid has removed the other 2,800 W",
                        expert="~2,050 W",
                    )),
                    TourChoice(correct=True, text=L(
                        novice="All 4,850 watts, because the liquid never leaves the server",
                        standard="All 4,850 W: the loops end at a radiator inside the chassis",
                        expert="All of it",
                    )),
                    TourChoice(text=L(
                        novice="None of it, because a liquid-cooled server sends its heat into water pipes",
                        standard="None: a liquid-cooled server hands its heat to facility water",
                        expert="0 W; facility water",
                    )),
                ],
                explanation=L(
                    novice="The liquid only moves the heat a short way, to a radiator inside the box. From there the fans blow it into the room. So every watt that goes in comes out as warm air, and no building water carries any of it.",
                    standard="The loops move heat from the GPUs to a radiator inside the chassis, and no further. Air watts equal server watts, and facility water is zero.",
                    expert="Radiator is in-chassis: air == IT, facility water 0.",
                ),
            ),
            duration_ms=28_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Liquid inside, air out",
            script=L(
                novice=(
                    "This is the most important moment in the tour. The server "
                    "is running flat out, at about 4,850 watts by our "
                    "estimate. The liquid carries 2,800 watts from the four "
                    "chips to the radiator. Then the fans blow that heat, and "
                    "all the rest, out of the back. Every watt that went in "
                    "comes out as warm air. The liquid is there to get the "
                    "heat off the small hot chips quickly. It does not reduce "
                    "what the room has to cool at all."
                ),
                standard=(
                    "Full load, about 4,850 W with the non-GPU, non-processor "
                    "watts estimated. 2,800 W crosses the loops to the "
                    "radiator, and all 4,850 W leaves the back as air. The "
                    "liquid buys density, 700 W off each GPU inside 4U. It "
                    "does not lighten the room's load by a single watt."
                ),
                expert="~4.85 kW in, all to air; 2.8 kW via loops. Density, not room relief.",
            ),
            camera=whole_map(anatomy),
            region_ids=["radiator", *_FANS, *GPU_REGIONS, *PUMP_REGIONS],
            layer_reveal=_LOOPS,
            trace_cursor=6,
            duration_ms=30_000,
        ),
        TourStep(
            id="the-pipe-that-is-not-there",
            title="No water leaves the box",
            script=L(
                novice=(
                    "Below the server we have drawn the water pipes that some "
                    "data centres use for cooling, and crossed them out. "
                    "Nothing connects to them. The counter for building water "
                    "has read zero through the whole tour."
                ),
                standard=(
                    "The pipe drawn outside the chassis is facility water, and "
                    "nothing is connected to it. That counter has been zero on "
                    "every step. Plan this server's room as you would for an "
                    "air-cooled one."
                ),
                expert="Facility water: unconnected, 0 W throughout.",
            ),
            camera=CameraTarget(x=10, y=30, w=80, h=36),
            region_ids=["facility-water"],
            layer_reveal=_LOOPS,
            trace_cursor=6,
            duration_ms=20_000,
        ),
        TourStep(
            id="lid-back-on",
            title="An air-cooled guest with liquid inside",
            script=L(
                novice=(
                    "The lid goes back on. Three power supplies can deliver "
                    "8,400 watts and a fourth is spare, so there is room to "
                    "spare. On the power-on page you can stop a pump and watch "
                    "what the server does."
                ),
                standard=(
                    "Lid on. 8,400 W usable on 3+1 supplies, about 58% used at "
                    "full load. The pump-out scenario on the power-on page "
                    "shows the fans going to full, then the shutdown."
                ),
                expert="3+1, 8.4 kW, ~58% used. Try pump-out.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=6,
            duration_ms=20_000,
        ),
    ]
    return Tour(
        id="xe8640-tour",
        title="PowerEdge XE8640: liquid inside, air out",
        intro=L(
            novice="A three-minute look inside a server with four AI chips, to find out where its heat goes.",
            standard="Three minutes inside the XE8640, following its heat from four GPUs to the hot aisle.",
            expert="XE8640 heat path, ~3 min.",
        ),
        steps=steps,
        photos=_photos(),
        sources=[TourSource(label=x.label, url=x.url) for x in anatomy.sources],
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
