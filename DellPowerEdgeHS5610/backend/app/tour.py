"""The narrated tour of the Dell PowerEdge HS5610: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats over
the block map between its two aisles, pinned to the service story. The
frontend player owns the clock; nothing here knows about time, IO or the web
(AST-checked in ``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``serviced-from-the-cold-aisle``: power is back after
the DIMM swap, the rear-I/O technician has made a third walk into the hot
aisle, and the cold-aisle technician made none for the repair. The beat
before it asks which step still needs the hot aisle in the cold-aisle build.

Layers (region id -> layer):

    0  the aisles and the chassis: supplies, brackets, cards, fans, bays
    1  the processors and the sixteen DIMM slots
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
SIGNATURE_STEP_ID = "serviced-from-the-cold-aisle"

_CHASSIS = 0
_BOARD = 1

_POWER = ["psu-1", "psu-2", "rail-bracket-1", "rail-bracket-2"]


def layer_map(anatomy: ServerAnatomy) -> dict[str, int]:
    return {r.id: _BOARD if r.kind in {"cpu", "dimm"} else _CHASSIS for r in anatomy.regions}


def build_tour(anatomy: ServerAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    rear = frame("hot-aisle", *_POWER)
    front = frame("cold-aisle", "front-bays", "fans")
    board = frame("cpu-1", "cpu-2", "dimm-a1", "dimm-b8", "bmc")

    steps = [
        TourStep(
            id="two-aisles",
            title="One server between two aisles",
            script=L(
                novice=(
                    "This is the Dell PowerEdge HS5610, a server about 4.3 "
                    "centimetres tall built for big cloud operators. We are "
                    "looking down on a map of it, not a photograph. Along the "
                    "bottom is the cold aisle, where cool air comes in and "
                    "where people normally work. Along the top is the hot "
                    "aisle, where every server's warm air goes. This tour "
                    "follows one memory repair in two versions of the server "
                    "and counts how often someone has to go into the hot "
                    "aisle."
                ),
                standard=(
                    "The PowerEdge HS5610, a 1U two-socket cloud-scale "
                    "server, drawn as a block map with its two aisles: cold "
                    "at the bottom, hot at the top. The tour follows one "
                    "server from racking to a DIMM replacement in the "
                    "rear-I/O build and the cold-aisle-service build, and "
                    "counts the walks into the hot aisle."
                ),
                expert="HS5610 block map between cold (bottom) and hot (top) aisles. Metric: hot-aisle entries.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_CHASSIS,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="racked-from-the-front",
            title="Racked from the front",
            script=L(
                novice=(
                    "Both versions slide into the rack from the cold aisle. "
                    "The cold-aisle version rides on special rails with a "
                    "bracket at each side of the back. Its own power leads "
                    "were plugged in on the bench, and the building's power "
                    "plugs into the brackets, so the server connects itself "
                    "when pushed home."
                ),
                standard=(
                    "Both builds are racked from the cold aisle. The "
                    "cold-aisle build rides Dell's blind-mate power rails: "
                    "static rails with pass-through brackets. PSU pigtails "
                    "are plugged in at chassis assembly and external power "
                    "into the outer brackets, so the chassis mates its "
                    "power as it latches."
                ),
                expert="Racked from the cold aisle. Blind-mate rails: pigtails at assembly, external power at outer bracket.",
            ),
            camera=whole_map(anatomy),
            region_ids=["cold-aisle", "front-bays", "rail-bracket-1", "rail-bracket-2"],
            layer_reveal=_CHASSIS,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="first-power-round-the-back",
            title="First power: both go round the back",
            script=L(
                novice=(
                    "Now the first surprise. The ordinary version needs its "
                    "power leads plugged in at the back, so its technician "
                    "walks into the hot aisle. You would expect the "
                    "cold-aisle version to skip this, but Dell's own "
                    "instructions for the rails end with: go around to the "
                    "hot aisle and plug in the power supplies to power on "
                    "the server. So both make one trip on the first day. "
                    "The twin shows it because Dell wrote it, and does not "
                    "guess why."
                ),
                standard=(
                    "First power. The rear-I/O build's two cords go into its "
                    "PSUs at the back: one hot-aisle entry. Dell's procedure "
                    "for the blind-mate rails ends with \"Go around to the "
                    "hot aisle and plug in the PSUs to power on the "
                    "server.\" The twin shows that walk as Dell's "
                    "documented step and leaves it unresolved: one entry "
                    "each."
                ),
                expert="Dell step 3: \"Go around to the hot aisle and plug in the PSUs.\" Entries 1/1.",
            ),
            camera=rear,
            region_ids=["hot-aisle", *_POWER],
            layer_reveal=_CHASSIS,
            trace_cursor=1,
            duration_ms=30_000,
        ),
        TourStep(
            id="what-the-hot-aisle-is",
            title="What the hot aisle is",
            script=L(
                novice=(
                    "Switched on from the front, the server turns its "
                    "electricity into heat and its fans blow that heat out "
                    "of the back. With the twin's example numbers, 800 "
                    "watts carried by 80 cubic feet of air a minute, 24 "
                    "degree air comes out at 41.6 degrees. A hot aisle full "
                    "of such servers is at least that warm. That is the air "
                    "a technician stands in back there."
                ),
                standard=(
                    "Running. The exhaust follows from the energy balance, "
                    "dT = P / (rho c_p Vdot): 800 W through 80 CFM raises "
                    "24 C inlet air by 17.6 K to 41.6 C. Power and airflow "
                    "are illustrative, not Dell figures. A hot aisle of "
                    "such servers is at least this warm."
                ),
                expert="dT = 800 / (1206 x 0.0378) = 17.6 K; exhaust 41.6 C (illustrative).",
            ),
            camera=whole_map(anatomy),
            region_ids=["fans", "hot-aisle", "cold-aisle"],
            layer_reveal=_CHASSIS,
            trace_cursor=2,
            duration_ms=28_000,
        ),
        TourStep(
            id="not-hot-swappable",
            title="A failing DIMM, and no hot swap",
            script=L(
                novice=(
                    "Months later the management chip reports that one "
                    "memory stick, in slot A1, keeps making errors. Memory "
                    "cannot be changed while the server runs, in either "
                    "version, and Dell says the special rails do not allow "
                    "parts inside to be swapped while it runs. So the "
                    "repair starts by switching the server off from the "
                    "front."
                ),
                standard=(
                    "The BMC reports errors on DIMM A1 (the twin's "
                    "example). DIMMs are not hot-swappable, and Dell says "
                    "the blind-mate rails \"do not allow for hot-swapping "
                    "of internal components or in-rack serviceability\". "
                    "Both builds power down from the front."
                ),
                expert="DIMM A1 errors (illustrative). No hot-swap on these rails. Power down, front.",
            ),
            camera=board,
            region_ids=["bmc", "dimm-a1", "cpu-1"],
            layer_reveal=_BOARD,
            trace_cursor=4,
            duration_ms=26_000,
        ),
        TourStep(
            id="unplugged-or-nothing-to-unplug",
            title="Unplugged at the back, or nothing to unplug",
            script=L(
                novice=(
                    "To come out of the rack the server must lose its "
                    "power. The ordinary version's leads are plugged in at "
                    "the back, so its technician makes a second trip into "
                    "the hot aisle to pull them out. The cold-aisle version "
                    "has nothing to pull: its power runs through the rail "
                    "brackets and opens by itself as the server slides "
                    "forward."
                ),
                standard=(
                    "The rear-I/O build's cords come out at the back: a "
                    "second hot-aisle entry. The cold-aisle build's power "
                    "parts at the rail brackets as the chassis slides, "
                    "which is what Dell's article means by removing the "
                    "server \"without needing hot-aisle access\"."
                ),
                expert="Rear-I/O: unplug at rear, entry 2. Cold-aisle: blind-mate parts on slide-out.",
            ),
            camera=whole_map(anatomy),
            region_ids=["hot-aisle", "cold-aisle", *_POWER],
            layer_reveal=_BOARD,
            trace_cursor=5,
            duration_ms=26_000,
        ),
        TourStep(
            id="dimm-out-front",
            title="The DIMM is swapped at the front",
            script=L(
                novice=(
                    "Both servers slide out of the front onto a bench, the "
                    "lid comes off and the bad stick is replaced. The rails "
                    "do not hold the server while you work on it, so it "
                    "comes all the way out. Everything here happens in the "
                    "cool aisle, for both."
                ),
                standard=(
                    "Both chassis come out of the front, the cover comes off "
                    "and DIMM A1 is replaced, all in the cold aisle. The "
                    "rails are static, so there is no service position on "
                    "them."
                ),
                expert="Slide out, swap A1, cold aisle. Static rails: no on-rail service.",
            ),
            camera=front,
            region_ids=["cold-aisle", "front-bays"],
            layer_reveal=_BOARD,
            trace_cursor=6,
            duration_ms=24_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The repaired server is about to go back in and get "
                        "its power back. Over everything so far, one step in "
                        "the cold-aisle version has sent its technician into "
                        "the hot aisle. Which one?"
                    ),
                    standard=(
                        "Power is about to come back. One step so far has "
                        "sent the cold-aisle build's technician into the hot "
                        "aisle. Which?"
                    ),
                    expert="Which step put the cold-aisle technician in the hot aisle?",
                ),
                choices=[
                    TourChoice(correct=True, text=L(
                        novice="Plugging in the power supplies on the very first day, because Dell's instructions say to",
                        standard="First power on install day: Dell's step 3",
                        expert="Install step 3",
                    )),
                    TourChoice(text=L(
                        novice="Pulling the power leads out before the server slid forward",
                        standard="Unplugging power before the slide-out",
                        expert="Pre-slide-out unplug",
                    )),
                    TourChoice(text=L(
                        novice="Changing the memory stick itself",
                        standard="The DIMM swap",
                        expert="DIMM swap",
                    )),
                ],
                explanation=L(
                    novice=(
                        "It was the first day. Dell's own rail instructions "
                        "end with going round to the hot aisle to plug in the "
                        "power supplies. The repair itself, from switching "
                        "off to sliding back in, never needed the trip: the "
                        "power comes and goes through the rails."
                    ),
                    standard=(
                        "Dell's install step 3: \"Go around to the hot aisle "
                        "and plug in the PSUs to power on the server.\" The "
                        "repair itself never needed the trip; power parts "
                        "and mates through the rail brackets."
                    ),
                    expert="Step 3 on install day. The service cycle itself: zero entries.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Serviced from the cold aisle",
            script=L(
                novice=(
                    "Here the two versions part for good. The ordinary one "
                    "needs its leads plugged back in, so its technician "
                    "walks into the hot aisle a third time, into air at "
                    "least 41.6 degrees warm. The cold-aisle technician "
                    "pushes the server home and its power reconnects "
                    "through the rails. The whole repair was done from the "
                    "front. So far that is three trips round the back "
                    "against one, and the one was the first day's."
                ),
                standard=(
                    "Power back. The rear-I/O build's cords go back in at "
                    "the rear: a third entry into an aisle at least 41.6 C. "
                    "The cold-aisle build blind-mated on slide-in and was "
                    "repaired without an entry. Three against one, and the "
                    "one is Dell's install step 3."
                ),
                expert="Rear-I/O: replug, entry 3, >= 41.6 C. Cold-aisle: 0 entries for the repair; total 1.",
            ),
            camera=whole_map(anatomy),
            region_ids=["hot-aisle", "cold-aisle", *_POWER],
            layer_reveal=_BOARD,
            trace_cursor=8,
            duration_ms=34_000,
        ),
        TourStep(
            id="three-against-one",
            title="Three against one",
            script=L(
                novice=(
                    "Both servers are switched on again and the technicians "
                    "leave. Every later repair like this adds two trips "
                    "round the back for the ordinary version and none for "
                    "the cold-aisle one. The rail facts and the trip on the "
                    "first day are Dell's. The ordinary version's steps, "
                    "the minutes and the temperatures are the twin's "
                    "examples."
                ),
                standard=(
                    "Back in service. Each further repair like this one "
                    "adds two hot-aisle entries to the rear-I/O build and "
                    "none to the cold-aisle build. The rail behaviour and "
                    "step 3 are Dell's; the rear-I/O procedure, durations, "
                    "power and airflow are the twin's."
                ),
                expert="Per repair: +2 vs +0 entries. Rails and step 3 sourced; rest illustrative.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_CHASSIS,
            trace_cursor=10,
            duration_ms=22_000,
        ),
    ]

    return Tour(
        id="poweredge-hs5610-tour",
        title="Where the technician stands: an HS5610 repaired two ways",
        intro=L(
            novice=(
                "A guided walk through one server's first day and one memory "
                "repair, in two versions at once, counting the trips into the "
                "hot aisle. Sit back and watch, or pause and click anything to "
                "look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk from racking to a replaced DIMM in the "
                "rear-I/O and cold-aisle-service builds. Watch it play, or "
                "pause and explore; Resume tour brings the camera back."
            ),
            expert="Narrated two-build service walk-through. Pause to explore.",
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
