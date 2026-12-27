"""The narrated tour of NVIDIA DRIVE Hyperion: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that move a camera across the architecture map, peel it from the sensors
and the vehicle's own actuators to the power feeds and command paths and,
last, the two computers and their software, pin the trace at the moments
that carry the story, and narrate each one. The frontend player owns the
clock; nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``fault-without-a-gap``: the computer holding
authority faults at 90 km/h, and the vehicle is at no instant without a
healthy, verified, computing channel. Every claim the scripts make is one
the engine, the anatomy or ``tests/test_engine.py`` already makes; the
trace index named in each beat is the step whose description says the same
thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model:

    0  what meets the world: the four sensor groups, and the vehicle's
       steering and brakes
    1  what connects: each channel's power feed and command path, and the
       cross-check between the channels
    2  what decides: the two Thor computers and the software on them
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
from .models import VehicleAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "fault-without-a-gap"

#: Photographs of real parts the tour may show. Each is a local file under
#: ``frontend/public/photos``, fetched and locked by ``scripts/fetch_images.py``
#: (``images.json``, ``photos.lock.json``). ``url``, ``caption`` and ``credit``
#: are literals copied from the lock; ``twinkit/tests/test_images.py`` fails if
#: they drift.
PHOTOS = [
    TourPhoto(
        id="roof-lidar-volvo-ex90",
        url="/photos/roof-lidar-volvo-ex90-1600.webp",
        caption=(
            "A lidar above the windscreen of a Volvo EX90 (made by Luminar). An "
            "example of the sensor type on a production car; it is not a picture "
            "of the Hyperion reference sensor set."
        ),
        credit="Ciggsaftrcryi · CC0 · Wikimedia Commons",
    ),
    TourPhoto(
        id="drive-px-2015",
        url="/photos/drive-px-2015-1600.webp",
        caption=(
            "Not a DRIVE AGX Thor: NVIDIA DRIVE PX, the first computer in the "
            "DRIVE line, shown by NVIDIA at Computex in 2015, with two Tegra X1 "
            "processors on one board. Hyperion's two Thor computers are its "
            "descendants."
        ),
        credit="NVIDIA Taiwan · CC BY 2.0 · Wikimedia Commons",
    ),
]

#: The regions each photograph illustrates. A step may show a photo only
#: while it lights at least one of them (``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, list[str]] = {
    "roof-lidar-volvo-ex90": ["lidar"],
    "drive-px-2015": ["thor-a", "thor-b"],
}

_OUTSIDE = 0
_WIRING = 1
_COMPUTE = 2

_SENSORS = ["cameras", "radars", "lidar", "ultrasonics"]
#: Everything a hot channel B lights while it is not in authority.
_B_HOT = ["feed-b", "thor-b", "os-b"]


def layer_map(anatomy: VehicleAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"compute", "software"}:
            layers[region.id] = _COMPUTE
        elif region.kind in {"feed", "link", "crosscheck"}:
            layers[region.id] = _WIRING
        else:
            layers[region.id] = _OUTSIDE
    return layers


def build_tour(anatomy: VehicleAnatomy) -> Tour:
    """The Hyperion tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="two-computers-one-vehicle",
            title="Two computers for one vehicle",
            script=L(
                novice=(
                    "This is NVIDIA DRIVE Hyperion, a blueprint for the "
                    "electronics of a self-driving car. NVIDIA does not "
                    "build the car; car makers build to this design. The "
                    "picture is a map, not a drawing of a car. The car's "
                    "senses are on the left and its steering and brakes "
                    "are on the right. In between are two lanes, and each "
                    "lane holds one complete computer. The question this "
                    "tour answers is why there are two, and what the "
                    "second one is doing for the whole journey. Everything "
                    "is switched off for now."
                ),
                standard=(
                    "This is NVIDIA DRIVE Hyperion, the reference "
                    "architecture vehicle makers build automated vehicles "
                    "to, drawn as a logical map. Sensing is on the left, "
                    "the vehicle's own steering and brakes on the right, "
                    "and between them two control channels, each a DRIVE "
                    "AGX Thor computer with its own power feed, software "
                    "and command path. Two counters read zero: seconds "
                    "without a safe controller, and single points of "
                    "failure. The vehicle is parked."
                ),
                expert=(
                    "DRIVE Hyperion, logical map. Sensors left, actuators "
                    "right, two symmetric control channels between. Parked."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="thirty-six-sensors",
            title="Thirty-six sensors of four kinds",
            script=L(
                novice=(
                    "The car is switched on, and its senses wake up. "
                    "NVIDIA's design lists 14 cameras, 9 radars, one laser "
                    "scanner called a lidar, and 12 short-range parking "
                    "sensors. Notice that these are not copies of one "
                    "another. A camera is dazzled by low sun; a radar is "
                    "not. A radar gives a blurry picture; a lidar gives a "
                    "sharp one. Using different kinds means one bad "
                    "condition does not blind the car. Each strip is drawn "
                    "tall enough to touch both lanes, because both "
                    "computers look at the same road."
                ),
                standard=(
                    "Power on, and the sensor suite comes up: 14 cameras, "
                    "9 radars, 1 lidar and 12 ultrasonics, NVIDIA's October "
                    "2025 counts for Hyperion 10 (a September 2026 NVIDIA "
                    "post says three lidars). The redundancy here is diversity, "
                    "not duplication. There is a single lidar, and three "
                    "kinds of long-range sensor, so losing any one kind "
                    "leaves two. Each strip spans both lanes; how the "
                    "reference design wires sensors to the two computers "
                    "is not published, and the map's reading is that each "
                    "group reaches both."
                ),
                expert=(
                    "14 cameras, 9 radars, 1 lidar, 12 ultrasonics. "
                    "Redundancy by modality diversity. Fan-out to both "
                    "SoCs is the twin's reading."
                ),
            ),
            camera=frame(*_SENSORS, pad=2.0),
            region_ids=list(_SENSORS),
            layer_reveal=_WIRING,
            trace_cursor=1,
            duration_ms=26_000,
            photo_id="roof-lidar-volvo-ex90",
        ),
        TourStep(
            id="two-verified-channels",
            title="Two verified channels before the car may move",
            script=L(
                novice=(
                    "Here are the two computers. Each has its own power "
                    "supply and its own copy of the software, and each "
                    "has just finished checking itself. The small block "
                    "between them has lit up: they have begun watching "
                    "each other, like two pilots who keep an eye on one "
                    "another. The count of computers ready to drive reads "
                    "two. In this simulation the car may only start "
                    "driving itself when it reads two. Setting off with "
                    "one would mean the spare was already used up."
                ),
                standard=(
                    "Both DRIVE AGX Thor computers have booted DriveOS and "
                    "passed their self-tests, and the cross-check between "
                    "them is live. Each channel has its own power feed, "
                    "which is the vehicle maker's to provide. Safe "
                    "controllers reads 2 of 2, and the twin gates "
                    "automated driving on exactly that. NVIDIA states "
                    "DriveOS 6.0 is certified ASIL D conformant; the "
                    "engagement rule and the cross-check are the twin's "
                    "reading of redundant compute."
                ),
                expert=(
                    "Both channels hot, cross-monitoring up, "
                    "safeControllers 2. Engage gate is the twin's rule."
                ),
            ),
            camera=frame("feed-a", "os-a", "feed-b", "os-b", pad=2.0),
            region_ids=["feed-a", "thor-a", "os-a", "feed-b", "thor-b", "os-b", "crosscheck"],
            layer_reveal=_COMPUTE,
            trace_cursor=2,
            duration_ms=28_000,
            photo_id="drive-px-2015",
        ),
        TourStep(
            id="one-drives-one-shadows",
            title="One drives, the other computes unused",
            script=L(
                novice=(
                    "The car is now on the motorway at 90 km/h, driving "
                    "itself. Computer A, in the top lane, is in charge. "
                    "Computer B is not resting. It reads the same cameras "
                    "and radars and works out the whole drive for itself, "
                    "moment by moment, and nobody uses its answers. That "
                    "is a whole computer's effort thrown away for eleven "
                    "minutes, and a counter on the panel adds it up. Keep "
                    "that cost in mind. In a moment you will see what it "
                    "pays for."
                ),
                standard=(
                    "Cruise at 90 km/h, 25 metres per second. Channel A "
                    "holds authority. Channel B is a hot standby: same "
                    "sensor inputs, its own trajectory every cycle, its "
                    "command path dark. The standby-compute counter has "
                    "reached 660 seconds of work nobody used. That is the "
                    "standing cost of the design, paid on every trip "
                    "whether or not anything fails. Which Thor drives and "
                    "what the other runs are not published by NVIDIA."
                ),
                expert=(
                    "25 m/s. A in authority, B hot shadow, shadowMs "
                    "660,000. Role assignment unpublished."
                ),
            ),
            camera=frame("thor-a", "link-a", "thor-b", "os-b", pad=2.0),
            region_ids=["thor-a", "os-a", "link-a", "thor-b", "os-b", "crosscheck"],
            layer_reveal=_COMPUTE,
            trace_cursor=4,
            duration_ms=28_000,
        ),
        TourStep(
            id="no-arbiter",
            title="Nothing in the middle that both depend on",
            script=L(
                novice=(
                    "Look at how the computers reach the steering and "
                    "brakes. Each has its own wire. There is no box in "
                    "between that picks which computer to listen to. That "
                    "is deliberate. If there were such a box and it "
                    "broke, both computers would be cut off at once, and "
                    "having two would have bought nothing. The simulation "
                    "checks this by taking away each part of the picture "
                    "in turn and asking whether the car could still "
                    "drive. The answer is yes every time, so the second "
                    "counter reads zero."
                ),
                standard=(
                    "Each channel has its own command path to the "
                    "vehicle, and the map draws no arbiter between the "
                    "computers and the actuators. A selector that both "
                    "channels passed through would be a single point of "
                    "failure. The engine tests the map for exactly that: "
                    "it removes each region in turn and asks whether a "
                    "complete channel and a long-range sensor remain. The "
                    "count is zero. The actuators themselves are left out "
                    "of the count and belong to the vehicle maker. NVIDIA "
                    "publishes none of this wiring."
                ),
                expert=(
                    "Separate command paths, no arbiter. "
                    "singlePointsOfFailure 0 by single-removal analysis "
                    "of the map; actuators out of scope."
                ),
            ),
            camera=frame("link-a", "link-b", "actuation", pad=2.0),
            region_ids=["link-a", "actuation"],
            layer_reveal=_COMPUTE,
            trace_cursor=4,
            duration_ms=26_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer (spec 29).
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The car is travelling at 90 km/h and the computer that is "
                        "driving it is about to break down. A safe controller means a "
                        "working, checked computer that is ready to drive. For how long "
                        "do you think the car will have no safe controller?"
                    ),
                    standard=(
                        "Channel A's computer is about to fault at 90 km/h. For how long "
                        "will the vehicle be without a safe controller?"
                    ),
                    expert=(
                        "Thor A faults at 90 km/h: seconds without a safe controller?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "For some seconds, while the second computer starts up and takes "
                            "over"
                        ),
                        standard=(
                            "For some seconds, while the second computer starts up and takes "
                            "over the drive"
                        ),
                        expert=(
                            "Seconds: standby boots, then takes over"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "Until the car has stopped, because once the driving computer has "
                            "failed nothing safe is in charge"
                        ),
                        standard=(
                            "Until the vehicle stops: with the driving computer gone, nothing "
                            "safe is in control"
                        ),
                        expert=(
                            "Until standstill; no safe controller remains"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "For no time at all. The second computer was already checked and "
                            "working, and the steering and brakes keep their last order for a "
                            "moment"
                        ),
                        standard=(
                            "For zero seconds: the standby was already verified and "
                            "computing, and the actuators hold the last command briefly"
                        ),
                        expert=(
                            "Zero: hot standby, brief actuator hold"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The steering and brakes keep their last good order for 120 "
                        "milliseconds, which is exactly 3.0 metres of road at 25 metres a "
                        "second, while computer B notices that A has gone silent. The "
                        "time without a safe controller stays at zero, because B had been "
                        "checked and was working out the drive the whole time. If the "
                        "second computer were kept switched off until needed, the same "
                        "count would be 20 seconds. With only one computer it would be "
                        "47. These timings are examples, and NVIDIA does not publish how "
                        "the handover works."
                    ),
                    standard=(
                        "The actuators hold the last valid command for 120 ms, exactly "
                        "3.0 metres at 25 m/s, while B's cross-check registers the "
                        "silence. Seconds without a safe controller stays at zero, "
                        "because channel B was verified and computing throughout. The "
                        "same ledger with a cold standby reads 20 seconds; with one "
                        "computer, 47. The timings are illustrative and NVIDIA publishes "
                        "no handover mechanism."
                    ),
                    expert=(
                        "120 ms hold, 3.0 m at 25 m/s; zero seconds without a safe "
                        "controller, B verified and computing. Cold standby: 20 s; one "
                        "computer: 47. Illustrative; mechanism unpublished."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The driving computer fails, and there is no gap",
            script=L(
                novice=(
                    "Computer A fails at 90 km/h. It is drawn with a red "
                    "dashed outline, and its wire to the brakes has gone "
                    "dark. This is a real failure. For 120 thousandths of "
                    "a second no new instructions reach the steering, "
                    "and the car travels three metres doing what it was "
                    "last told. But look at the top counter: seconds "
                    "with no working computer ready is still zero. "
                    "Computer B, in the lower lane, is lit. It was "
                    "already running, already watching the same road, and "
                    "already knew what to do next. The car was briefly "
                    "without fresh orders. It was never without a "
                    "computer fit to give them. Had the spare been "
                    "switched off to save power, starting it now would "
                    "take twenty seconds and half a kilometre."
                ),
                standard=(
                    "Channel A's Thor faults at 90 km/h. The fault is "
                    "present on the page: thor-a is dashed, A's software "
                    "and command path are dark, and safe controllers has "
                    "fallen from 2 to 1. The actuators hold the last "
                    "valid command for 120 ms, exactly 3.0 metres at 25 "
                    "m/s, while B's cross-check registers the silence. "
                    "Seconds without a safe controller stays at zero, "
                    "because channel B was verified and computing "
                    "throughout. The same ledger run with a cold standby "
                    "reads 20 seconds; with one computer, 47. The "
                    "timings are illustrative and the handover is the "
                    "twin's model: NVIDIA says the redundant design "
                    "supports fail-operational driving if a compute "
                    "component fails, and publishes no handover mechanism "
                    "or timing."
                ),
                expert=(
                    "A faults at 25 m/s. 120 ms hold, 3.0 m, within "
                    "budget. safeControllers 1, unsafe time 0: B hot. "
                    "Cold standby 20 s, single 47.12 s. Modelled."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[*_B_HOT, "crosscheck", "actuation"],
            layer_reveal=_COMPUTE,
            trace_cursor=5,
            duration_ms=40_000,
        ),
        TourStep(
            id="a-stop-not-the-trip",
            title="The spare buys a stop, not the rest of the trip",
            script=L(
                novice=(
                    "Computer B is now driving, and it does not carry on "
                    "to the destination. It has no spare of its own any "
                    "more. If it failed too, nothing would be left. So it "
                    "does the careful thing: hazard lights on, slow down "
                    "gently, move over to the hard shoulder, and stop. "
                    "That takes about 45 seconds here and is the longest "
                    "part of the story. This is the honest answer to what "
                    "the second computer is for. The passenger will "
                    "notice the fault. The trip ends at the roadside. But "
                    "it ends as a calm stop with a working computer in "
                    "charge all the way down."
                ),
                standard=(
                    "Channel B holds authority, its command path lit for "
                    "the first time, and performs a minimal-risk "
                    "manoeuvre: decelerate from 90 km/h, reach the "
                    "shoulder, stop. It is the longest stage of the trace "
                    "and the cost of the idea. With one safe controller "
                    "the vehicle can drive and may not keep driving, so "
                    "redundancy buys a controlled stop and not the "
                    "remainder of the trip. NVIDIA's safety report says a "
                    "level 4 system must reach a minimal-risk condition "
                    "after a failure and that the condition varies with "
                    "the failure; which one its software picks for a "
                    "compute fault is not published, and the 45 seconds "
                    "is illustrative."
                ),
                expert=(
                    "B in authority; MRM 90 to 0 km/h, 45 s "
                    "(illustrative), max dwell. Margin 0, so stop."
                ),
            ),
            camera=frame("thor-b", "link-b", "actuation", pad=2.0),
            region_ids=["thor-b", "os-b", "link-b", "actuation"],
            layer_reveal=_COMPUTE,
            trace_cursor=7,
            duration_ms=30_000,
        ),
        TourStep(
            id="stopped-and-counted",
            title="Stopped, and the ledger closes",
            script=L(
                novice=(
                    "The car is stopped at the side of the road with its "
                    "brakes on, and Computer B is still running, holding "
                    "the brakes and keeping the record. Read the numbers "
                    "one last time. Seconds with no working computer "
                    "ready: zero, through a real failure at motorway "
                    "speed. Parts that could have stopped the car on "
                    "their own: zero. The numbers that are not zero are "
                    "the price: a tenth of a second without fresh orders, "
                    "and eleven minutes of a second computer's work that "
                    "nobody needed. One more thing to remember. NVIDIA "
                    "supplies the computers and sensors. How they hand "
                    "over is this simulation's own model."
                ),
                standard=(
                    "Minimal-risk condition: stationary, secured, channel "
                    "B still in authority. The ledger closes exactly: "
                    "660 s under A, 57 s under B, 0.12 s held, 25 s "
                    "before departure, 742.12 s elapsed. Both hero "
                    "counters read zero, as on every step. The two "
                    "computers, the 36 sensors and DriveOS are NVIDIA's; "
                    "the handover, its timings and the vehicle's own "
                    "redundant power and actuators are not. Compare the "
                    "DellPowerEdgeC6600 twin, whose neighbours never "
                    "notice a fault. Here the neighbour's whole job is to "
                    "notice."
                ),
                expert=(
                    "Secured on B. Ledger sums to elapsed. Both counters "
                    "0 throughout. Parts NVIDIA's; handover modelled."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=8,
            duration_ms=24_000,
        ),
    ]

    return Tour(
        id="drive-hyperion-tour",
        title="Inside DRIVE Hyperion: a fault at speed and no gap",
        intro=L(
            novice=(
                "A guided walk through a self-driving car's two computers "
                "as one of them fails on the motorway, narrated beat by "
                "beat. Sit back and watch, or pause and click anything to "
                "look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through the two control channels while "
                "one drives, faults at speed, and the other brings the "
                "vehicle to a stop. Watch it play, or pause and explore; "
                "Resume tour brings the camera back."
            ),
            expert="Narrated handover walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=PHOTOS,
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: VehicleAnatomy) -> TourResponse:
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
