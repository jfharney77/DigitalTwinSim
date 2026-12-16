"""The narrated tour of the PowerEdge T160: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats
that move a camera around a small tower server in a branch office, take the
cover off, pin the year's trace at the moments that carry the story, and
narrate each one. The frontend player owns the clock; nothing here knows
about time, IO or the web (AST-checked in ``tests/test_tour.py``, the same
rule as ``engine.py``).

The signature beat is ``no-second-anything``: the one power supply fails,
the wall socket is still live, and everything behind it is dark, the
management controller included. The beat before it asks the reader what
will happen. Every claim the scripts make is one the engine, the anatomy or
``tests/test_engine.py`` already makes; the trace index named in each beat
is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model:

    0  the building: the room's air and the wall socket
    1  with the cover off: the supply, the drives, the fans, the ports,
       the slots and the boot module
    2  the processor and memory on the board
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
SIGNATURE_STEP_ID = "no-second-anything"

_BUILDING = 0
_COVER_OFF = 1
_ON_THE_BOARD = 2

_ROOM = ["room-intake", "room-exhaust"]
_OUTLET = "wall-outlet"


def layer_map(anatomy: TowerAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"cpu", "memory"}:
            layers[region.id] = _ON_THE_BOARD
        elif region.kind in {"room", "outlet"}:
            layers[region.id] = _BUILDING
        else:
            layers[region.id] = _COVER_OFF
    return layers


_QUESTION = TourQuestion(
    prompt=L(
        novice=(
            "Next, the power supply fails. The wall socket still works, and "
            "the two disk drives each hold a full copy of the data. What "
            "happens to the server?"
        ),
        standard=(
            "On the next beat the power supply fails. The wall socket is "
            "still live and the drives are a mirror. What happens?"
        ),
        expert="Next: PSU fault, socket live, RAID 1 healthy. Outcome?",
    ),
    choices=[
        TourChoice(
            text=L(
                novice=(
                    "A second power supply takes over, the way it does in "
                    "bigger servers, and nobody notices."
                ),
                standard="A second supply takes the load, as in a larger server.",
                expert="Redundant PSU carries it.",
            ),
        ),
        TourChoice(
            text=L(
                novice=(
                    "The server is down until someone brings a new power "
                    "supply and fits it, because there is no second one."
                ),
                standard=(
                    "The server is down until a new supply is fitted, "
                    "because there is no second one."
                ),
                expert="The server is down: no second one.",
            ),
            correct=True,
        ),
        TourChoice(
            text=L(
                novice=(
                    "The server stops, but its small management computer "
                    "stays on and tells head office what went wrong."
                ),
                standard=(
                    "The server stops, but iDRAC9 stays up on standby power "
                    "and reports the fault."
                ),
                expert="Host down, iDRAC up on standby.",
            ),
        ),
    ],
    explanation=L(
        novice=(
            "Dell's guide says this server supports one AC cabled power "
            "supply unit, and it lists no way to fit a second. So when that "
            "one part fails, the server is down. The mirror keeps the data "
            "safe on both drives, but nothing can read it. And iDRAC9, the "
            "small management computer, was running on the same power "
            "supply, so it goes dark too and cannot report anything."
        ),
        standard=(
            "Dell's guide says the T160 supports one AC cabled power supply "
            "unit and lists no redundant option, so the server is down. The "
            "mirror protects the data and not the service. iDRAC9 runs on "
            "the standby output of that same supply, so it is dark as well."
        ),
        expert=(
            "One AC cabled power supply, no redundant option. RAID 1 is "
            "irrelevant to a power fault, and iDRAC9 shares the rail."
        ),
    ),
)


def build_tour(anatomy: TowerAnatomy) -> Tour:
    """The T160 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="one-of-everything",
            title="A server with one of everything",
            script=L(
                novice=(
                    "This is a Dell PowerEdge T160, seen from the side with "
                    "the front on the left. It is a server, a computer that "
                    "runs day and night for a whole office, built as a "
                    "small tower that stands on the floor. It is sold to "
                    "shops and branch offices, often with nobody on site "
                    "who looks after computers. Bigger servers have two of "
                    "every important part. This one has one power supply, "
                    "one processor and one main fan. The counter called "
                    "single points of failure already reads two, before it "
                    "is even plugged in."
                ),
                standard=(
                    "This is the Dell PowerEdge T160 from the side, front "
                    "at the left: a single-socket 3U tower for a small "
                    "business or a branch office. Dell's guide says it "
                    "supports one AC cabled power supply unit. There is one "
                    "processor socket, and the drives are cabled inside the "
                    "chassis. So this tour keeps a different ledger from "
                    "the rack servers': parts with no spare, and hours of "
                    "downtime. The first already reads two."
                ),
                expert=(
                    "T160, side view, front left. One cabled PSU, one "
                    "socket, cabled drives. Exposed single points: 2 before "
                    "power is applied."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_BUILDING,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="one-cord-one-supply",
            title="One cord, one supply",
            script=L(
                novice=(
                    "We take the cover off and plug in the power cord. "
                    "There is one cord because there is one power supply, "
                    "at the top of the back. The server is still off, but a "
                    "small management computer called iDRAC9 has woken up. "
                    "It lets someone at head office see the machine and "
                    "switch it on from far away. It runs on a trickle of "
                    "power from that same one power supply, about 7 watts "
                    "at the wall, an illustrative figure. Keep that in "
                    "mind."
                ),
                standard=(
                    "Cover off, the one C13 cord into the wall. The supply "
                    "brings up its standby output and iDRAC9, the "
                    "management controller, boots on it. About 7 W leaves "
                    "the wall, an illustrative figure, and at 2% of the "
                    "supply's rating it is below anything Dell's efficiency "
                    "table covers. Note where iDRAC9's power comes from: "
                    "the same single supply as everything else."
                ),
                expert=(
                    "Standby only, iDRAC9 up, ~7 W wall (illustrative, "
                    "below the published efficiency range). iDRAC shares "
                    "the one PSU."
                ),
            ),
            camera=frame("psu", _OUTLET, "idrac"),
            region_ids=[_OUTLET, "psu", "idrac"],
            layer_reveal=_COVER_OFF,
            trace_cursor=1,
            duration_ms=26_000,
        ),
        TourStep(
            id="the-one-spare",
            title="The one part with a spare",
            script=L(
                novice=(
                    "The server starts and checks itself. At the front are "
                    "two disk drives. Each holds a full copy of everything "
                    "on the other, which is called a mirror. If one fails, "
                    "the other carries on. This is the only place in this "
                    "server where a part has a spare, and the owner chose "
                    "it. The third drive space and the cage below are "
                    "empty. Without the mirror, the counter of parts with "
                    "no spare would read three."
                ),
                standard=(
                    "Self-test finds two 3.5-inch SATA drives on the "
                    "chipset controller, mirrored by S160, Dell's software "
                    "RAID. That pair is the build's only redundancy, and it "
                    "is why the counter reads two and not three. The drives "
                    "are cabled, with no hot-swap trays, which will matter "
                    "when one has to be changed."
                ),
                expert=(
                    "Two cabled SATA drives, S160 RAID 1 on the chipset: "
                    "the only redundancy. Without it the count is 3."
                ),
            ),
            camera=frame("drive-1", "drive-2", "drive-3", "sata-s160"),
            region_ids=["drive-1", "drive-2", "sata-s160"],
            layer_reveal=_COVER_OFF,
            trace_cursor=3,
            duration_ms=26_000,
        ),
        TourStep(
            id="a-working-day",
            title="A working day",
            script=L(
                novice=(
                    "A month later, on an ordinary day. The one processor "
                    "and its memory are doing the office's work. The parts "
                    "use 100 watts and the wall supplies 120, because every "
                    "power supply loses some of what it takes in. Those "
                    "watts are illustrative, but the share lost comes from "
                    "Dell's own table. Nothing is wrong. The counter still "
                    "reads two, because it does not count faults. It counts "
                    "the parts that have no spare: the power supply and the "
                    "processor."
                ),
                standard=(
                    "Office hours. The DC load is 100 W, an illustrative "
                    "figure, a third of the 300 W supply's rating, where "
                    "Dell's targets put it at 83.3% efficient: 120 W at the "
                    "wall. The room is 13 °C under the A2 limit and "
                    "downtime is zero. The counter reads two all the same, "
                    "because it measures exposure and not health."
                ),
                expert=(
                    "100 W DC (illustrative), 33% load, 83.3%: 120 W wall. "
                    "Headroom 13 °C. Exposed single points 2."
                ),
            ),
            camera=frame("cpu", "dimm-1", "dimm-4", "psu"),
            region_ids=["cpu", "dimm-1", "dimm-2", "psu"],
            layer_reveal=_ON_THE_BOARD,
            trace_cursor=5,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-closet-afternoon",
            title="A hot afternoon in a closet",
            script=L(
                novice=(
                    "Summer. The server has been moved into a closet with "
                    "the door shut, and on a hot afternoon the air in there "
                    "reaches 38 °C, an illustrative figure. This server was "
                    "bought in the standard version, which Dell allows to "
                    "run in air up to 35 °C. So it is 3 degrees past its "
                    "limit. It keeps running and nothing in the office "
                    "shows it. Dell sells versions for 40 and 45 °C, chosen "
                    "when ordering, and those versions cannot have certain "
                    "extras."
                ),
                standard=(
                    "A summer afternoon in a closed closet: 38 °C, an "
                    "illustrative figure. This is the standard A2 build, "
                    "stated for 10 to 35 °C, so ambient headroom is minus "
                    "3 °C and the step is out of specification. The same "
                    "air is inside the A3 option by 2 °C and the A4 option "
                    "by 7 °C. Those are order-time choices, and in them "
                    "Dell does not support the BOSS-N1 module."
                ),
                expert=(
                    "Closet 38 °C (illustrative): A2 headroom -3 °C. A3 +2, "
                    "A4 +7; both exclude BOSS-N1."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[*_ROOM, "fan-std"],
            layer_reveal=_ON_THE_BOARD,
            trace_cursor=6,
            duration_ms=30_000,
            question=_QUESTION,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="No second anything",
            script=L(
                novice=(
                    "Day 200. The power supply fails and the server stops. "
                    "Look at the picture: the wall socket is still lit, and "
                    "nothing else is. A bigger server would have a second "
                    "power supply to carry on. Dell does not sell one for "
                    "this server. The small management computer has gone "
                    "dark too, because it ran on the same power supply, so "
                    "head office cannot see what happened. The two drives "
                    "still hold their copies of the data, and nobody can "
                    "reach them. The server is down until a person arrives "
                    "with a new part. The red ring that was always around "
                    "the power supply is now solid: it marked the part that "
                    "just failed."
                ),
                standard=(
                    "Day 200: the power supply fails and the server is "
                    "down. Dell's guide says the T160 supports one AC "
                    "cabled power supply unit and lists no redundant "
                    "option, so there is no second supply to take the load. "
                    "The wall socket is live and is the only thing lit. "
                    "iDRAC9 is dark as well, since it ran on the same "
                    "supply's standby output, so nothing reports the fault. "
                    "The mirror is intact and makes no difference. The ring "
                    "that was always there is around the part that just "
                    "failed. From here the ledger that counts is hours."
                ),
                expert=(
                    "PSU fault: server down. One cabled supply, no "
                    "redundant option. iDRAC9 dark with it. RAID 1 intact, "
                    "irrelevant. Downtime starts."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[_OUTLET],
            layer_reveal=_ON_THE_BOARD,
            trace_cursor=7,
            duration_ms=34_000,
        ),
        TourStep(
            id="a-day-for-one-part",
            title="A day for one part",
            script=L(
                novice=(
                    "A new power supply arrives the next day and someone "
                    "fits it. It is inside the case, held by screws, with "
                    "cables to the main board, so the job takes about an "
                    "hour with the cover off. The office was without its "
                    "server for 24 hours in all, an illustrative figure. "
                    "With a spare power supply kept in a cupboard, the same "
                    "fault would have cost one hour. The counter still "
                    "reads two, because the new power supply is as alone "
                    "as the old one."
                ),
                standard=(
                    "The replacement arrives on a next-business-day service "
                    "level and is fitted: cover off, cables off the board, "
                    "screws out, slide and lift. The outage is 24 hours, an "
                    "illustrative figure, 23 of them waiting. With a spare "
                    "supply on the shelf the same fault costs the one hour "
                    "of fitting. Exposure is unchanged at two."
                ),
                expert=(
                    "Cabled PSU replaced: 24 h down (illustrative), 23 h of "
                    "it waiting. Spare on shelf: 1 h. Exposed points still "
                    "2."
                ),
            ),
            camera=frame("psu", _OUTLET, "idrac"),
            region_ids=["psu", _OUTLET],
            layer_reveal=_ON_THE_BOARD,
            trace_cursor=9,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-drive-that-had-a-spare",
            title="The drive that had a spare",
            script=L(
                novice=(
                    "Day 290. One of the two disk drives fails, and this "
                    "time nothing stops. The other drive has a full copy "
                    "and carries on alone. That is what a spare buys. But "
                    "the counter has gone from two to three, because the "
                    "drive that is left now has no spare of its own. "
                    "Changing the broken drive will mean switching the "
                    "server off for about half an hour, an illustrative "
                    "figure, at a time the office picks."
                ),
                standard=(
                    "Day 290: a mirrored drive fails. The array is degraded "
                    "and the server stays up, with no downtime added. The "
                    "same kind of event as the supply fault, and the "
                    "opposite result, because this is the part the owner "
                    "doubled. The counter rises to three until the mirror "
                    "is rebuilt. The swap is a planned half hour, an "
                    "illustrative figure, because Dell's procedure for a "
                    "cabled drive begins with a shutdown."
                ),
                expert=(
                    "Mirror member fails: degraded, up, downtime +0. "
                    "Exposed points 3 until rebuilt. Cabled swap: 0.5 h "
                    "planned (illustrative)."
                ),
            ),
            camera=frame("drive-1", "drive-2", "drive-3", "sata-s160"),
            region_ids=["drive-1", "sata-s160"],
            layer_reveal=_ON_THE_BOARD,
            trace_cursor=10,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-years-ledger",
            title="The year's ledger",
            script=L(
                novice=(
                    "The cover goes back on and the year ends. The server "
                    "was unavailable for 24 and a half hours. Twenty-four "
                    "of them came from the one failed part that had no "
                    "spare. Half an hour came from the drive that did. The "
                    "electricity came to about 737 kilowatt-hours, and the "
                    "more efficient power supply would have saved about 59 "
                    "of them at best. All of these figures are "
                    "illustrative. For a small server with one of "
                    "everything, the number to plan around is hours "
                    "without it, and the cheapest way to cut them is a "
                    "spare part in a cupboard."
                ),
                standard=(
                    "The year's ledger, all of it illustrative: 24.5 hours "
                    "down, 24 from the one part that cannot be doubled; one "
                    "afternoon outside the ambient class; about 737 kWh at "
                    "the wall, of which the 500 W Platinum supply would "
                    "save about 59 at best. Doubling everything Dell lets "
                    "you double leaves the counter at two. The T560 twin in "
                    "this repo shows the other design: two supplies, one "
                    "cord pulled, and the server carries on."
                ),
                expert=(
                    "Year (illustrative): 24.5 h down, 24 from the PSU; one "
                    "step out of A2; ~737 kWh, Platinum saves ~59 at best. "
                    "Floor of the counter: 2. Contrast: T560, 1+1 supplies."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_BUILDING,
            trace_cursor=13,
            duration_ms=30_000,
        ),
    ]

    return Tour(
        id="t160-tour",
        title="A T160's year at a branch office",
        intro=L(
            novice=(
                "A guided walk through one year of a small server that has "
                "no spare parts, narrated beat by beat. Sit back and watch, "
                "or pause and click anything to look closer; the tour waits "
                "for you."
            ),
            standard=(
                "A narrated walk through the tower server's year. Watch it "
                "play, or pause and explore; Resume tour brings the camera "
                "back."
            ),
            expert="Narrated T160 year. Pause to explore; resume restores framing.",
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
