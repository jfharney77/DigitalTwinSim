"""The narrated tour of the PowerEdge T560: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that move a camera around a tower server standing in an office, take the
side panel off, pin the office-day trace at the moments that carry the
story, and narrate each one. The frontend player owns the clock; nothing
here knows about time, IO or the web (AST-checked in ``tests/test_tour.py``,
the same rule as ``engine.py``).

The signature beat is ``no-data-hall-required``: eight hours of work beside
a person, on one wall socket, with the count of things the server needs
from a data hall at zero. Every claim the scripts make is one the engine,
the anatomy or ``tests/test_engine.py`` already makes; the trace index named
in each beat is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model:

    0  what you see and reach from outside: the room, the wall socket, the
       drive bay at the front and the power supplies at the rear
    1  with the side panel off: the fans, the storage controller, and the
       ports, slots and boot module of the rear column
    2  the processors and memory on the board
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
from .models import TowerAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "no-data-hall-required"

_OUTSIDE = 0
_PANEL_OFF = 1
_ON_THE_BOARD = 2

_PSUS = ["psu-1", "psu-2"]
_ROOM = ["room-intake", "room-exhaust"]
_CPUS = ["cpu-1", "cpu-2"]
_DIMMS = ["dimm-a", "dimm-b", "dimm-c", "dimm-d"]
_FANS = [f"fan-{i}" for i in range(1, 9)]
_OUTLET = "wall-outlet"


def layer_map(anatomy: TowerAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"cpu", "memory"}:
            layers[region.id] = _ON_THE_BOARD
        elif region.kind in {"room", "outlet", "power", "storage"}:
            layers[region.id] = _OUTSIDE
        else:
            layers[region.id] = _PANEL_OFF
    return layers


def build_tour(anatomy: TowerAnatomy) -> Tour:
    """The T560 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-server-beside-a-desk",
            title="A server with no server room",
            script=L(
                novice=(
                    "This is a Dell PowerEdge T560, seen from the side with "
                    "the front on the left. It is a server, a computer that "
                    "runs day and night for a whole office, built as a "
                    "tower that stands on the floor. Most servers live in "
                    "special rooms with heavy wiring, strong air "
                    "conditioning and no people. This one is for places "
                    "that have none of that. So the picture includes two "
                    "things a server drawing normally leaves out: the air "
                    "of the room, at the far left and far right, and a "
                    "wall socket at the top right. Nothing is plugged in "
                    "yet."
                ),
                standard=(
                    "This is the Dell PowerEdge T560 from the side, front "
                    "at the left: a two-socket tower with sixteen memory "
                    "slots and a bay of drives. A rack server is designed "
                    "for a room built around it. A tower is for a site "
                    "with no such room, so the drawing includes the "
                    "building: room air at the intake and the exhaust, and "
                    "one wall socket. The build is the quietest one Dell "
                    "tested. It is unplugged and every counter reads zero."
                ),
                expert=(
                    "T560, side view, front left. Room air and one wall "
                    "outlet are on the map. Dell's Near Desk build. No AC."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="one-wall-socket",
            title="One wall socket",
            script=L(
                novice=(
                    "We take the side panel off and plug in both power "
                    "cords. They are the same kind of cord a desktop PC "
                    "uses, and they go into an ordinary wall socket. The "
                    "server has two power supplies, at the top of the "
                    "back, so that it keeps running if one fails. They "
                    "work out for themselves that the socket gives 120 "
                    "volts. Only one small part wakes: a management "
                    "computer called iDRAC9, which lets someone look after "
                    "the server from elsewhere. It uses about as much "
                    "power as a night light, an illustrative figure."
                ),
                standard=(
                    "Panel off, both C13 cords into the wall. The two "
                    "supplies sense 120 V, which Dell calls low line, and "
                    "bring up standby power. iDRAC9, the management "
                    "controller, boots on it; nothing else draws anything. "
                    "About 13 W leaves the wall, an illustrative figure, "
                    "which is a tenth of an ampere on a circuit that "
                    "carries 12 A continuously. That socket is the whole "
                    "of this server's power infrastructure."
                ),
                expert=(
                    "Low line sensed, standby only, iDRAC9 up. ~13 W "
                    "(illustrative), 0.11 A of 12 A continuous."
                ),
            ),
            camera=frame(*_PSUS, _OUTLET, "idrac"),
            region_ids=[_OUTLET, *_PSUS, "idrac"],
            layer_reveal=_PANEL_OFF,
            trace_cursor=1,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-room-is-the-cooling",
            title="The room is the cooling system",
            script=L(
                novice=(
                    "The power button is pressed and eight fans start "
                    "turning in a wall across the middle of the case. "
                    "They pull the room's air in at the front, push it "
                    "over the warm parts and blow it out of the back, "
                    "into the same room. In a server room the cold air "
                    "and the hot air are kept apart and the building "
                    "takes the heat away. Here there is only the office. "
                    "All the electricity the server uses turns into "
                    "warmth in this room."
                ),
                standard=(
                    "The main rails come up and the eight-fan wall "
                    "starts. Air comes from the room through the drive "
                    "bay and goes back to the room at the rear. A rack "
                    "server exhausts into a hot aisle that the building "
                    "deals with; a tower exhausts into the air it will "
                    "breathe again. The trace asserts the consequence on "
                    "every step: heat into the room equals power from "
                    "the wall."
                ),
                expert=(
                    "Rails up, eight fans. Intake and exhaust are the same "
                    "room, no containment. Room heat equals wall power."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[*_FANS, *_ROOM],
            layer_reveal=_PANEL_OFF,
            trace_cursor=2,
            duration_ms=26_000,
        ),
        TourStep(
            id="quiet-at-idle",
            title="How loud, by Dell's own table",
            script=L(
                novice=(
                    "The server has started and is waiting for work. Now "
                    "we can say how loud it is, using Dell's own "
                    "measurement: 4.3 bels of sound power. Dell sorts "
                    "servers into five loudness classes. The quietest "
                    "class is for a machine that sits on a desk beside "
                    "someone, and the two loudest are for server rooms. "
                    "At 4.3 bels this build is inside the quietest class. "
                    "That is because of what is fitted: two modest "
                    "processors, half the memory slots filled, four "
                    "drives and no extra cards."
                ),
                standard=(
                    "Idle, with the operating system up. Dell's guide "
                    "gives its quietest tested build a sound power level "
                    "of 4.3 bels and 35 dB(A) at a bystander's position. "
                    "Dell also publishes five acoustical categories; the "
                    "first, table-top in an office, allows 4.7 bels at "
                    "idle. Placing this build in category 1 is the twin's "
                    "arithmetic on those two tables. The build is two "
                    "125 W processors, eight memory modules, four drives "
                    "and empty card slots."
                ),
                expert=(
                    "Idle: LwA,m 4.3 B, 35 dB(A) (Dell). Category 1 limit "
                    "4.7 B; placement is the twin's."
                ),
            ),
            camera=frame(*_FANS, *_CPUS, *_DIMMS),
            region_ids=[*_FANS, *_CPUS, *_DIMMS],
            layer_reveal=_ON_THE_BOARD,
            trace_cursor=4,
            duration_ms=28_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Next the server works through a full office day with "
                        "a person sitting beside it. The twin runs four tests "
                        "on every step. Does the power supply work on this "
                        "wall voltage? Is the circuit big enough? Is the noise "
                        "within one of Dell's office categories? Is the room "
                        "below 35 °C? Each test that fails counts as one thing "
                        "the server would need a data centre for. How many "
                        "will this build fail during office hours?"
                    ),
                    standard=(
                        "Office hours come next, under load, beside a person. "
                        "Four tests run on every step: does the supply run at "
                        "this voltage, is the circuit large enough, is the "
                        "sound in an office category, is the room under 35 °C. "
                        "Each failure is one data-hall requirement. How many "
                        "does this build fail?"
                    ),
                    expert=(
                        "Office hours under load. Four tests: supply at this "
                        "voltage, circuit size, office acoustic category, room "
                        "under 35 °C. How many data-hall requirements?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "One. A server that is quiet enough when idle gets "
                            "louder once it starts working, and that takes its "
                            "noise out of the office categories."
                        ),
                        standard=(
                            "One: quiet at idle, but under load the sound "
                            "leaves the office categories."
                        ),
                        expert=(
                            "One: acoustics fail under load."
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "None. All four tests pass and the count is zero, "
                            "so the server asks the building for nothing but a "
                            "socket and a room."
                        ),
                        standard=(
                            "None. All four tests pass and the count is zero."
                        ),
                        expert=(
                            "None: the count is zero."
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "One. A two-processor server at work needs more "
                            "current than an ordinary shared 15 amp office "
                            "circuit can carry all day."
                        ),
                        standard=(
                            "One: a working two-socket server needs more than "
                            "a shared 15 A office circuit carries "
                            "continuously."
                        ),
                        expert=(
                            "One: the 15 A circuit is too small."
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "Dell's figure for this quietest build while working "
                        "is 4.4 bels, and the quietest office category allows "
                        "5.0, so the noise test passes. The server takes 2.38 "
                        "A from the wall, out of the 12 A that a 15 A circuit "
                        "carries continuously, so the circuit test passes with "
                        "room to spare. The power supplies run at this voltage "
                        "and the room is under 35 °C. All four pass, so the "
                        "count is zero. That is true of this build, and other "
                        "builds of the same server do not pass."
                    ),
                    standard=(
                        "Dell's operating figure for the quietest build is 4.4 "
                        "bels, inside category 1's limit of 5.0. The wall "
                        "carries 2.38 A of the 12 A a 15 A circuit carries "
                        "continuously. The supply runs at this voltage and the "
                        "room is under 35 °C, so all four tests pass and the "
                        "count is zero. That is a property of this build."
                    ),
                    expert=(
                        "4.4 bels against category 1's 5.0; 2.38 A of 12 A "
                        "continuous; supply runs at low line; room under 35 "
                        "°C. All four pass: zero."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="No data hall required",
            script=L(
                novice=(
                    "Here is the part of the day the server was bought "
                    "for: eight hours of work with a person sitting next "
                    "to it. Working, it makes 4.4 bels, hardly more than "
                    "when it was idle, and still inside Dell's quietest "
                    "class. It takes about a fifth of what the wall "
                    "socket can safely give for hours on end. Look at the "
                    "counter called data-hall requirements. It adds up "
                    "four things a server might need that an office does "
                    "not have: special high-voltage wiring, a bigger "
                    "circuit, a room with nobody in it, and cooled air. "
                    "It reads zero."
                ),
                standard=(
                    "Office hours, the longest stage in the trace. Dell's "
                    "operating figure for the quietest build is 4.4 bels "
                    "and 36 dB(A), inside category 1's limit of 5.0. The "
                    "wall carries 2.38 A of the 12 A a 15 A circuit "
                    "carries continuously. Four tests run on every step: "
                    "does the supply run at this voltage, is the circuit "
                    "large enough, is the sound in an office category, is "
                    "the room under 35 °C. All four pass, so the count of "
                    "data-hall requirements is zero. Nothing is asked of "
                    "the building but a socket and a room."
                ),
                expert=(
                    "8 h operating: 4.4 B, 36 dB(A), category 1; 2.38 A "
                    "of 12 A. dataHallRequirements 0 by four computed "
                    "tests."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[_OUTLET, *_PSUS, *_FANS, *_ROOM],
            layer_reveal=_ON_THE_BOARD,
            trace_cursor=5,
            duration_ms=40_000,
        ),
        TourStep(
            id="louder-doing-nothing",
            title="Louder doing nothing",
            script=L(
                novice=(
                    "In the evening the air conditioning goes off and the "
                    "room warms to 28 degrees. The server has nothing to "
                    "do, but warm air cools less well, so the fans speed "
                    "up. Doing nothing in a warm room, it makes 5.0 bels: "
                    "about four times the sound power it made while "
                    "working in a cool one. It moves into Dell's second "
                    "class, for a machine on the floor by someone's feet. "
                    "That is still an office class. How loud a server is "
                    "depends on its room as well as its work."
                ),
                standard=(
                    "The room reaches 28 °C and the server, idle, gets "
                    "louder than it was under load: Dell's figure is 5.0 "
                    "bels and 42 dB(A), against 4.4 bels operating at "
                    "23 °C. The fans follow inlet temperature. By the "
                    "idle limits that is category 2, floor-standing in an "
                    "office; Dell defines the categories at 23 °C, so "
                    "using them here is the twin's reading. The count "
                    "stays at zero, with the margin spent by the room and "
                    "not by the workload."
                ),
                expert=(
                    "Idle at 28 °C: 5.0 B, 42 dB(A) (Dell), above "
                    "operating at 23 °C. Category 2 by idle limit, the "
                    "twin's reading."
                ),
            ),
            camera=frame("room-intake", "drive-bay", *_FANS),
            region_ids=["room-intake", *_FANS],
            layer_reveal=_ON_THE_BOARD,
            trace_cursor=6,
            duration_ms=28_000,
        ),
        TourStep(
            id="one-cord-out",
            title="One cord out",
            script=L(
                novice=(
                    "The cleaner's vacuum pulls one power cord out of the "
                    "wall. Nobody vacuums around the cables in a server "
                    "room, but in an office this is an ordinary evening. "
                    "The second power supply takes the whole load at once "
                    "and the server carries on. Two supplies protect "
                    "against a pulled cord or a failed supply. They do "
                    "not protect against the socket itself going dead, "
                    "because both cords are plugged into it."
                ),
                standard=(
                    "A cord is knocked out. The supplies are 1+1 "
                    "redundant, so the remaining one carries the server: "
                    "its input rises to the full wall draw and the other "
                    "falls to zero, with the sum unchanged. The amperes "
                    "on the circuit do not move, since both cords share "
                    "one socket. Redundant supplies cover a cord or a "
                    "supply. The circuit is still a single point of "
                    "failure, which a data hall answers with two feeds."
                ),
                expert=(
                    "Cord A out; B carries all; wall amps unchanged. 1+1 "
                    "covers PSU or cord, not the single circuit."
                ),
            ),
            camera=frame(*_PSUS, _OUTLET, "idrac"),
            region_ids=[_OUTLET, "psu-2"],
            layer_reveal=_ON_THE_BOARD,
            trace_cursor=7,
            duration_ms=26_000,
        ),
        TourStep(
            id="the-same-box-elsewhere",
            title="The same box, somewhere else",
            script=L(
                novice=(
                    "The panel goes back on, the cord goes back in, and "
                    "the room cools. The server returns to 4.3 bels for "
                    "the night. All day it stayed inside what an office "
                    "can give. That was because of the parts chosen. "
                    "Dell's tables show the same model with powerful "
                    "graphics cards and the biggest power supplies: it "
                    "reaches 8.6 bels, louder than Dell allows even for a "
                    "server room that people rarely enter, and its power "
                    "supplies cannot give their full output from an "
                    "ordinary 120-volt socket. That version belongs in a "
                    "different room."
                ),
                standard=(
                    "Cord back, room cool, idle at 4.3 bels. Across the "
                    "day the count of data-hall requirements was zero on "
                    "every step, and that was a property of the build. "
                    "Dell's guide calls the T560 appropriate for an "
                    "attended data center and says lower output is "
                    "attainable by configuration. Its loudest tested "
                    "column reaches 8.6 bels operating, above the "
                    "unattended-data-center limit of 7.7, and its 2,400 W "
                    "supply gives 1,400 W at 120 V and draws 16 A. With "
                    "those parts the same chassis needs a 200-240 V "
                    "circuit and a room nobody sits in."
                ),
                expert=(
                    "Settled at 4.3 B; requirements 0 all day. Counter-"
                    "case: 8.6 B operating, 2,400 W PSU at 1,400 W/16 A "
                    "low line."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=8,
            duration_ms=30_000,
        ),
    ]

    return Tour(
        id="t560-tour",
        title="A T560's day in an office",
        intro=L(
            novice=(
                "A guided walk through one day of a server that stands "
                "beside a desk, narrated beat by beat. Sit back and watch, or "
                "pause and click anything to look closer; the tour waits for "
                "you."
            ),
            standard=(
                "A narrated walk through the tower server's office day. Watch "
                "it play, or pause and explore; Resume tour brings the camera "
                "back."
            ),
            expert="Narrated T560 office day. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: TowerAnatomy) -> TourResponse:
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
