"""The narrated tour of the PowerEdge C6600: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats
that move a camera across the enclosure map, peel it from the parts
reachable from the front and rear to the shared plant inside and, last, the
processors inside each sled, pin the trace at the moments that carry the
story, and narrate each one. The frontend player owns the clock; nothing
here knows about time, IO or the web (AST-checked in ``tests/test_tour.py``,
the same rule as ``engine.py``).

The signature beat is ``neighbours-never-notice``: sled 3 halts on a
hardware fault and the other three keep their state and their watts. Every
claim the scripts make is one the engine, the anatomy or
``tests/test_engine.py`` already makes; the trace index named in each beat
is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model:

    0  what you reach from the front and rear: drive bays, power supplies,
       each sled's ports and iDRAC
    1  inside the enclosure: fans, midplanes and power distribution, the
       chassis management board
    2  inside a sled: its processor and memory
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
from .models import ChassisAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "neighbours-never-notice"

_OUTSIDE = 0
_ENCLOSURE = 1
_SLED = 2

_FANS = [f"fan-{i}" for i in range(1, 5)]
_PLANT = [*_FANS, "psu-1", "psu-2", "power-dist", "cm-board"]
_IDRACS = [f"idrac-s{i}" for i in range(1, 5)]
#: The sleds that must not notice, and everything each of them owns.
_SURVIVORS = [
    f"{part}-s{i}" for i in (1, 2, 4) for part in ("drives", "cpu", "idrac", "nic")
]


def layer_map(anatomy: ChassisAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind == "compute":
            layers[region.id] = _SLED
        elif region.kind in {"cooling", "distribution", "chassis"}:
            layers[region.id] = _ENCLOSURE
        else:
            layers[region.id] = _OUTSIDE
    return layers


def build_tour(anatomy: ChassisAnatomy) -> Tour:
    """The C6600 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="four-servers-two-units",
            title="Four servers in two rack units",
            script=L(
                novice=(
                    "This is a Dell PowerEdge C6600: one box, two rack units "
                    "tall, holding four separate computers called sleds. The "
                    "picture is a map, not a photograph. Each sled is drawn "
                    "as its own lane running left to right, with its drive "
                    "bays at the front on the left and its network sockets "
                    "at the back on the right. The tall strips that cut "
                    "across all four lanes are the parts the sleds share. "
                    "Keep an eye on how few of those there are. No power is "
                    "connected yet."
                ),
                standard=(
                    "This is the Dell PowerEdge C6600, a 2U enclosure for "
                    "four independent server sleds, drawn as a logical map "
                    "with the front on the left. Each sled is a lane: the "
                    "drive bays cabled to it, its processor and memory, its "
                    "own iDRAC, its own ports. The strips crossing all four "
                    "lanes are what the sleds share. Two counters read "
                    "zero: parts shared beyond power and cooling, and "
                    "neighbours disturbed. No AC yet."
                ),
                expert=(
                    "C6600, 2U4N, logical map, front left. One lane per "
                    "sled; cross-lane strips are the shared plant. Dark."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="the-shared-plant",
            title="Everything the sleds share",
            script=L(
                novice=(
                    "Power arrives, and we look inside the box. Here is the "
                    "complete list of what the four sleds have in common. "
                    "Four fans, which pull air through all four sleds at "
                    "once. Two power supplies, either of which can run the "
                    "box if the other fails. A set of circuit boards that "
                    "carry the electricity to each sled. And one small "
                    "board, at the top, that runs the fans. That is all. "
                    "Every one of these parts is about electricity or air, "
                    "and none of them carries any data."
                ),
                standard=(
                    "AC is applied, and this is the whole of the shared "
                    "plant: four hot-swap fans, two hot-swap power supplies, "
                    "the midplanes and power distribution board that carry "
                    "power to the sleds, and the chassis management board "
                    "above them. Dell's guide lists that board without "
                    "detailing it; the twin reads it as the fans' and "
                    "supplies' controller. Nothing here carries data, and "
                    "none of it is a console you can log into."
                ),
                expert=(
                    "The plant: 4 fans, 2 PSUs, PDB and midplanes, CM "
                    "board. Power and air only; no data path, no console."
                ),
            ),
            camera=frame(*_PLANT, pad=1.0),
            region_ids=_PLANT,
            layer_reveal=_ENCLOSURE,
            trace_cursor=1,
            duration_ms=28_000,
        ),
        TourStep(
            id="four-controllers",
            title="Four management controllers, no fifth",
            script=L(
                novice=(
                    "The same moment, further back. Each sled has its own "
                    "small management computer, which Dell calls an iDRAC. "
                    "It wakes as soon as the box has power, before the main "
                    "processor, and it is how an administrator far away "
                    "switches that one sled on and checks its health. There "
                    "are four of them, one in each lane, each with its own "
                    "network socket and its own address. There is not a "
                    "fifth one for the box. To manage this box you manage "
                    "four servers."
                ),
                standard=(
                    "Still on standby power, look at the rear of each lane. "
                    "Every sled has its own iDRAC9, the baseboard "
                    "management controller, with its own network port, "
                    "address, event log and clock. All four have booted, "
                    "and they do not coordinate. StorageReview's review "
                    "notes the chassis has no dedicated management: there "
                    "is no chassis console, so four sleds are managed as "
                    "four servers."
                ),
                expert=(
                    "4x iDRAC9 up on standby, one per sled, each with its "
                    "own port and log. No chassis console."
                ),
            ),
            camera=frame(*_IDRACS, pad=3.0),
            region_ids=_IDRACS,
            layer_reveal=_ENCLOSURE,
            trace_cursor=1,
            duration_ms=26_000,
        ),
        TourStep(
            id="one-sled-starts",
            title="One sled starts, alone",
            script=L(
                novice=(
                    "Now we look inside a sled. Someone has asked sled 1 to "
                    "start, through its own management computer. Its "
                    "processor wakes and tests itself. Look down the other "
                    "three lanes: nothing. Nobody asked those sleds, and "
                    "nothing in the box starts one sled because another "
                    "started. Each has its own power button."
                ),
                standard=(
                    "Inside the sleds now. Sled 1 has been powered on "
                    "through its own iDRAC and is running POST, the "
                    "power-on self-test. Sleds 2, 3 and 4 are still in "
                    "standby. Nothing in the enclosure sequences the four, "
                    "because nothing in the enclosure is in charge of them. "
                    "The VxRail twin's four nodes power on in lockstep; "
                    "these do not."
                ),
                expert=(
                    "Sled 1 POSTs via its own iDRAC; 2 to 4 stay in "
                    "standby. No sequencer."
                ),
            ),
            camera=frame("cpu-s1", "idrac-s1", "cpu-s2", pad=2.0),
            region_ids=["cpu-s1", "idrac-s1"],
            layer_reveal=_SLED,
            trace_cursor=2,
            duration_ms=24_000,
        ),
        TourStep(
            id="four-boots-four-clocks",
            title="Four boots on four clocks",
            script=L(
                novice=(
                    "This is the longest stage. Sled 1 is finished and "
                    "doing real work, so its drive bays and network sockets "
                    "have lit up. Sleds 2 and 3 were started by other "
                    "people a little while apart, and each is somewhere in "
                    "its own self-test. Sled 4 has not been asked yet. The "
                    "four lanes show three different states. That is "
                    "normal here: each sled starts from its own drives, on "
                    "its own schedule. Four servers take four start-ups, "
                    "and that is the honest price of having four."
                ),
                standard=(
                    "The long stage. Sled 1 is in its operating system, its "
                    "bays and ports active. Sleds 2 and 3 were powered on "
                    "by their own administrators some seconds apart and are "
                    "each partway through POST. Sled 4 has not been asked. "
                    "The sled phases read os, post, post, standby, and at "
                    "no step of this stage do all four match. Each boots "
                    "from its own drives under its own iDRAC. The honest "
                    "cost: four boots, four firmware baselines."
                ),
                expert=(
                    "Max dwell: os, post, post, standby. Unsequenced. Four "
                    "boots, four baselines."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["drives-s1", "cpu-s1", "nic-s1", "cpu-s2", "cpu-s3"],
            layer_reveal=_SLED,
            trace_cursor=3,
            duration_ms=32_000,
        ),
        TourStep(
            id="one-set-of-fans",
            title="The one honest coupling: the fans",
            script=L(
                novice=(
                    "All four sleds are now working, each on a different "
                    "job. Sled 3 is the busiest, so it is the hottest. The "
                    "four fans belong to everyone, and they spin as fast as "
                    "the hottest sled needs. So the quieter sleds sit in "
                    "more breeze than they asked for. That costs a little "
                    "extra electricity for the fans. It costs the other "
                    "sleds no speed at all. This is the only way one sled "
                    "is ever felt by another, and the simulation shows it "
                    "openly."
                ),
                standard=(
                    "All four sleds are in their operating systems, at "
                    "about 260, 140, 330 and 190 W (illustrative). Sled 3 "
                    "is the hottest, and the shared fans run for it; taking "
                    "the hottest sled's request is the twin's reading, "
                    "since Dell does not publish the arbitration. The "
                    "others are over-cooled, which costs fan watts on the "
                    "shared supply and no compute. Wall power equals the "
                    "four sleds plus the plant, exactly."
                ),
                expert=(
                    "Four sleds in OS. Fans track the hottest (sled 3): "
                    "the only coupling, and it costs plant watts, not "
                    "compute."
                ),
            ),
            camera=frame(*_FANS, "cpu-s3", pad=1.0),
            region_ids=[*_FANS, "cpu-s3"],
            layer_reveal=_SLED,
            trace_cursor=5,
            question=TourQuestion(
                prompt=L(
                    novice="In a moment sled 3, the server working hardest, is going to stop dead because of a hardware fault. The other three servers share its box, its fans and its power supplies. What do you think happens to those three?",
                    standard="Sled 3, the hottest of the four, is about to halt on a fatal hardware fault. What changes for sleds 1, 2 and 4?",
                    expert="Sled 3 halts on a fatal fault. Effect on sleds 1, 2 and 4?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice="They slow down for a while, because the box has to rebuild whatever sled 3 was holding for the group",
                        standard="They slow down while the enclosure rebuilds what sled 3 was holding for the group",
                        expert="Degraded during an enclosure-level rebuild",
                    )),
                    TourChoice(correct=True, text=L(
                        novice="Nothing changes for them. They stay in the same state, at the same watts as before, and only the shared fans slow down",
                        standard="Nothing: the three stay in the same state, at the same watts, and only the shared fans slow",
                        expert="None: same state, at the same watts; shared fans slow",
                    )),
                    TourChoice(text=L(
                        novice="The box raises an alarm for the whole chassis and holds all four servers until someone clears it",
                        standard="A chassis-wide alarm is raised and all four sleds are held until it is cleared",
                        expert="Chassis-wide alarm; all four held",
                    )),
                ],
                explanation=L(
                    novice="The three neighbours are in the same state, using the same watts and lighting the same parts of the map as one step before, and the count of neighbours disturbed is zero. Sled 3 held nothing that belonged to them: no piece of a shared store of data, no vote in a cluster, no network path through its ports. The box has no alarm for the whole chassis to raise. Sled 3's own management controller records the fault. The shared fans slow down, because the hottest sled has left.",
                    standard="Sleds 1, 2 and 4 are in the same state, at the same watts, lighting the same regions as one step ago, and neighbours disturbed is zero. Nothing of theirs was inside sled 3: no stripe of a shared datastore, no cluster vote, no path through its ports. No chassis-wide alarm exists; sled 3's own iDRAC logs the fault. The shared fans slow, because the hottest sled left.",
                    expert="Neighbours disturbed is zero: same state, watts and regions as one step ago. No shared datastore stripe, cluster vote or path through sled 3. No chassis-wide alarm; its own iDRAC logs the fault. Fans slow.",
                ),
            ),
            duration_ms=28_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="One sled fails; three never notice",
            script=L(
                novice=(
                    "Here is the moment the whole tour has been leading to. "
                    "Sled 3 breaks: a memory fault stops its processor. Its "
                    "lane has gone dark, apart from its small management "
                    "computer, which stays awake to record what happened "
                    "and call for help. Now look at the three lanes that "
                    "are lit. Sleds 1, 2 and 4 are exactly as they were. "
                    "Same work, same electricity. Nothing they need was "
                    "inside sled 3: not their drives, not their network, "
                    "not their memory. The counter of disturbed neighbours "
                    "reads zero. Because sled 3 was the hottest, the "
                    "shared fans even slow down a little."
                ),
                standard=(
                    "Sled 3 halts on a fatal hardware fault. Its processor, "
                    "bays and ports are dark; its own iDRAC stays up on "
                    "standby power and logs the fault. The lit regions are "
                    "the three neighbours, and nothing about them has "
                    "changed: same state, same watts. Neighbours disturbed "
                    "reads zero, computed from the trace. There was no "
                    "shared datastore to rebuild, no vote to retake, no "
                    "path through sled 3's ports. The fans slow, because "
                    "the hottest sled left."
                ),
                expert=(
                    "Sled 3 down, its iDRAC up. Sleds 1, 2, 4 unchanged in "
                    "state and watts; neighboursDisturbed 0. Nothing to "
                    "rebuild. Fans fall."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[*_SURVIVORS, "idrac-s3"],
            layer_reveal=_SLED,
            trace_cursor=6,
            duration_ms=40_000,
        ),
        TourStep(
            id="pulled-and-blanked",
            title="Pulled from the rear, slot blanked",
            script=L(
                novice=(
                    "A technician slides the broken sled out of the back "
                    "while the other three keep working. Sled 3's "
                    "management computer leaves with it, so only three "
                    "answer now. Its drives are still in their bays at the "
                    "front, but they were wired to sled 3 alone, so they "
                    "sit dark and no other sled can read them. Then the "
                    "technician covers the empty slot with a blank panel. "
                    "The reason is the fans everyone shares: an open hole "
                    "would let the air escape the easy way and leave the "
                    "working sleds short."
                ),
                standard=(
                    "Sled 3 is pulled from the rear with the enclosure "
                    "running. Its iDRAC goes with it, so three controllers "
                    "answer. Its four bays keep their drives and stay dark: "
                    "they are cabled to that slot, and no neighbour adopts "
                    "them. The empty slot gets a blank, which Dell's guide "
                    "requires, because shared fans need every slot filled "
                    "or blanked to keep air moving through the sleds that "
                    "remain. Those three have not changed."
                ),
                expert=(
                    "Sled 3 pulled; 3 iDRACs answer; its bays orphaned. "
                    "Slot blanked for the shared airflow. Others unchanged."
                ),
            ),
            camera=frame(*_FANS, "cpu-s2", "cpu-s4", pad=1.0),
            region_ids=_FANS,
            layer_reveal=_SLED,
            trace_cursor=7,
            duration_ms=28_000,
        ),
        TourStep(
            id="four-again",
            title="Four independent servers again",
            script=L(
                novice=(
                    "A replacement sled went in, started by itself, and has "
                    "taken over the old sled's work. It did not have to "
                    "join anything or copy anything from its neighbours. "
                    "The box is back to four working servers, and both "
                    "counters still read zero. That is what this box is "
                    "for: four servers in the space of two, sharing power "
                    "and fans and nothing more. If the four are to work as "
                    "a team, software has to arrange it over ordinary "
                    "network cables. The box will not."
                ),
                standard=(
                    "A replacement sled was seated, booted alone with no "
                    "join and no resync, and is in its operating system. "
                    "Four sleds, four draws, the wall meter where it was "
                    "before the fault. Both counters read zero, as on "
                    "every step. The enclosure offers density and a shared "
                    "plant; any cluster is software over each sled's own "
                    "ports. The PhysicsMX7000 app is the other design, "
                    "where nothing in the chassis belongs to a sled."
                ),
                expert=(
                    "Replacement in OS, no join or resync. Both counters 0 "
                    "throughout. Clustering, if any, is software."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=9,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="c6600-tour",
        title="Inside a C6600: four servers and what they share",
        intro=L(
            novice=(
                "A guided walk through the box as its four computers start, "
                "work, and lose one of their number, narrated beat by beat. "
                "Sit back and watch, or pause and click anything to look "
                "closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through the enclosure while four sleds "
                "boot, run, and one fails. Watch it play, or pause and "
                "explore; Resume tour brings the camera back."
            ),
            expert="Narrated isolation walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: ChassisAnatomy) -> TourResponse:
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
