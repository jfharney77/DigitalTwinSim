"""The narrated tour of the PowerSwitch S5448F-ON leaf pair — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats that
start on two boxes and a rack of two-cable servers, peel to the arrangements
that make the two boxes one (interconnect, heartbeat, shared identity,
bonds), take one leaf away, and end on the whole picture. The frontend
player owns the clock; nothing here knows about time, IO or the web
(AST-checked in ``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``no-bond-goes-down``: leaf B reloads, every bond
drops to one member, and none goes down. Every claim the scripts make is one
the engine, the anatomy or ``tests/test_engine.py`` already makes; the trace
index named in each beat is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``FabricAnatomy`` is unchanged:

    0  the boxes: spines, uplinks, the two leaves, the servers
    1  the arrangements between them: interconnect, heartbeat, the logical
       switch, the bonds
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
from .models import FabricAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "no-bond-goes-down"

_BOXES = 0
_ARRANGEMENTS = 1

_ARRANGEMENT_KINDS = {"interconnect", "backup", "logical", "bond"}
_SPINES = ["spine-1", "spine-2"]
_LEAVES = ["leaf-a", "leaf-b"]
_BONDS = [f"bond-s{i}" for i in range(1, 5)]
_SERVERS = [f"server-s{i}" for i in range(1, 5)]
_ALL = [*_SPINES, "uplinks", "leaf-a", "vlti", "heartbeat", "leaf-b",
        "logical-switch", *_BONDS, *_SERVERS]


def layer_map(anatomy: FabricAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    return {
        r.id: (_ARRANGEMENTS if r.kind in _ARRANGEMENT_KINDS else _BOXES)
        for r in anatomy.regions
    }


def build_tour(anatomy: FabricAnatomy) -> Tour:
    """The S5448F-ON tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    pair_frame = frame(*_LEAVES, "vlti", "heartbeat", "logical-switch")
    rack_frame = frame(*_LEAVES, "logical-switch", *_BONDS, *_SERVERS)

    steps = [
        TourStep(
            id="two-boxes-two-cables",
            title="Two switches, and two cables from every server",
            script=L(
                novice=(
                    "This is the top of one rack in a data centre. The two "
                    "wide blocks in the middle are network switches, the "
                    "boxes that pass data between computers. They are two "
                    "Dell PowerSwitch S5448F-ON units, and they are drawn "
                    "the same size on purpose: neither is the main one. "
                    "Along the bottom are servers. Each server has two "
                    "network cables, one to each switch. At the top are the "
                    "spine switches that connect this rack to all the "
                    "others. Everything is switched off for now. The tour "
                    "is about what lets one of those two switches be "
                    "turned off later without any server noticing."
                ),
                standard=(
                    "One rack, top to bottom: two spines, the routed "
                    "uplinks, two PowerSwitch S5448F-ON leaves drawn as "
                    "mirror images, and a row of servers that each run one "
                    "100 GbE cable to each leaf. Each leaf is 1RU with 48 "
                    "server ports and eight 400 GbE ports. Dark for now. "
                    "As cabled, this is two separate networks; the tour "
                    "shows what makes it one."
                ),
                expert=(
                    "Two S5448F-ON leaves, dual-homed hosts, spines above. "
                    "Dark; no domain yet."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_BOXES,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="two-links-between",
            title="An interconnect, and a heartbeat that avoids it",
            script=L(
                novice=(
                    "Both switches have started, and now they find each "
                    "other. Look at the two small blocks between them. The "
                    "upper one is the interconnect: cables running "
                    "directly from one switch to the other. They use it to "
                    "keep their records identical, such as which server is "
                    "on which cable. The lower one is the heartbeat, a "
                    "short check-in sent every 30 seconds by a completely "
                    "different route, the management network. It is "
                    "smaller because it carries almost nothing. Its whole "
                    "purpose is one question: if the interconnect goes "
                    "quiet, has my partner died, or only the cables "
                    "between us?"
                ),
                standard=(
                    "The leaves form a VLT domain (Virtual Link Trunking, "
                    "OS10's name; SONiC calls it MC-LAG). Two paths join "
                    "them. The VLT interconnect, the VLTi, runs on two "
                    "400 GbE ports per leaf in this twin and carries table "
                    "synchronisation and failover traffic. The heartbeat "
                    "runs over out-of-band management every 30 seconds by "
                    "default and carries nothing else. It exists to tell a "
                    "dead peer from a dead interconnect."
                ),
                expert=(
                    "VLT domain: VLTi on 2 x 400G for sync, OOB heartbeat "
                    "at 30 s for split-brain arbitration."
                ),
            ),
            camera=pair_frame,
            region_ids=["leaf-a", "vlti", "heartbeat", "leaf-b"],
            layer_reveal=_ARRANGEMENTS,
            trace_cursor=2,
            duration_ms=28_000,
        ),
        TourStep(
            id="one-shared-identity",
            title="Both leaves answer to one name",
            script=L(
                novice=(
                    "Here is the trick. The two switches agree on one "
                    "shared identity, a hardware address that both of them "
                    "will give when a server asks who it is plugged into. "
                    "The long band that has lit up under both switches "
                    "stands for that identity. It is not a real box. It is "
                    "how the pair looks from below: one switch. The "
                    "switches also pick a primary and a secondary. That "
                    "sounds important and mostly is not. Both carry data "
                    "equally, and the roles only settle who takes the lead "
                    "on housekeeping and who steps back if they lose "
                    "touch with each other."
                ),
                standard=(
                    "The pair elects a primary and a secondary, leaf A and "
                    "leaf B here. The election is non-preemptive and the "
                    "role affects control decisions only; both leaves "
                    "forward. Then both adopt one shared VLT MAC as their "
                    "LACP system ID. The band under the leaves is the "
                    "result: a single link-aggregation partner made of two "
                    "switches. It spans both leaves on the map because it "
                    "belongs to neither."
                ),
                expert=(
                    "Non-preemptive election; shared vlt-mac as LACP "
                    "system ID. One logical partner."
                ),
            ),
            camera=pair_frame,
            region_ids=["leaf-a", "vlti", "heartbeat", "leaf-b", "logical-switch"],
            layer_reveal=_ARRANGEMENTS,
            trace_cursor=3,
            duration_ms=28_000,
        ),
        TourStep(
            id="bonds-see-one-switch",
            title="Every server bonds its two cables",
            script=L(
                novice=(
                    "Now the servers connect. Each one wants to join its "
                    "two cables into a bond: a single connection made of "
                    "two wires, twice as fast and able to survive losing "
                    "one. The standard way of doing this only joins cables "
                    "that lead to the same switch. So each server asks "
                    "down both cables, who are you? Both switches give the "
                    "shared address. The server concludes that both cables "
                    "go to one switch, and bonds them. The server needed "
                    "no special software and has no idea there are two "
                    "boxes up there. All 48 servers in the rack do this, "
                    "four of them drawn here."
                ),
                standard=(
                    "The servers run LACP, the standard link-aggregation "
                    "protocol, which bundles links only when the partner "
                    "on each reports the same system ID. Both leaves "
                    "report the shared MAC, so each server aggregates one "
                    "link to each leaf into a 200 Gb/s bond. The server's "
                    "configuration is what it would be against a single "
                    "switch. All 48 bonds are up with two members; four "
                    "are drawn."
                ),
                expert=(
                    "Standard 802.3ad on hosts; same partner ID on both "
                    "links. 48 LAGs, 2 members each."
                ),
            ),
            camera=rack_frame,
            region_ids=["leaf-a", "leaf-b", "logical-switch", *_BONDS, *_SERVERS],
            layer_reveal=_ARRANGEMENTS,
            trace_cursor=4,
            duration_ms=28_000,
        ),
        TourStep(
            id="both-leaves-carry",
            title="Both switches work all the time",
            script=L(
                novice=(
                    "The rack is running. Every server sends data up both "
                    "cables at once, and each switch passes its share up "
                    "to the spines at the top. Neither switch is a spare "
                    "waiting for the other to fail. That is good value: "
                    "the rack gets the capacity of two switches every day. "
                    "It is also where the cost of this design hides. A "
                    "rack that uses both switches has only half its "
                    "capacity left when one of them is away. Keep that in "
                    "mind for the next step."
                ),
                standard=(
                    "Active/active forwarding. Each server hashes flows "
                    "across both bond members, and each leaf routes what "
                    "it receives up its own six 400 GbE uplinks: 9,600 "
                    "Gb/s toward the servers and 4,800 Gb/s toward the "
                    "spines across the pair, with an illustrative port "
                    "split. There is no standby, so there is no spare "
                    "capacity either. The PowerStore twin's two nodes "
                    "make the same trade in storage."
                ),
                expert="Active/active: 9,600 down, 4,800 up. No standby capacity.",
            ),
            camera=whole_map(anatomy),
            region_ids=_ALL,
            layer_reveal=_ARRANGEMENTS,
            trace_cursor=5,
            duration_ms=24_000,
            # Spec 29: asked after this beat is narrated; the signature beat that
            # follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Leaf B is about to be restarted to load new software. While it "
                        "restarts, every cable that runs to it goes dead. Each of the "
                        "48 servers has joined its two cables, one to each switch, into "
                        "a single connection called a bond. What do you think happens "
                        "to those 48 bonds?"
                    ),
                    standard=(
                        "Leaf B is about to reload into its new image, and every link "
                        "to it will drop. What happens to the 48 server bonds?"
                    ),
                    expert=(
                        "Leaf B reloads: state of the 48 bonds?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "They all go down for a moment, because each server has to set "
                            "its bond up again with the one switch that is left"
                        ),
                        standard=(
                            "All 48 go down briefly while LACP renegotiates with leaf A, "
                            "then come back"
                        ),
                        expert=(
                            "All flap; LACP renegotiates with A"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "All 48 stay up. Each one carries on with the single cable it "
                            "has left, so the rack has half its usual capacity"
                        ),
                        standard=(
                            "All 48 stay up on one member each, at 50% capacity"
                        ),
                        expert=(
                            "All up, one member, 50% capacity"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "All 48 stay up and nothing is lost, because leaf A takes over "
                            "leaf B's share and the rack keeps its full capacity"
                        ),
                        standard=(
                            "All 48 stay up at full capacity, because leaf A absorbs leaf "
                            "B's share"
                        ),
                        expert=(
                            "All up, full capacity on A"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "Leaf B's server cables, its uplinks and the link between the "
                        "two switches all drop together. Every bond loses one of its "
                        "two cables, moves its traffic onto the other, and stays up. "
                        "The number of bonds down is zero, because one switch is still "
                        "passing traffic and it answers with the same shared identity. "
                        "The same restart on a single switch would put 48 servers "
                        "offline. There is a cost, and the counters show it: one cable "
                        "per bond, 50% capacity, and data that was in transit on leaf "
                        "B's cables is lost."
                    ),
                    standard=(
                        "Leaf B's server links, uplinks and the VLTi drop together. "
                        "Every bond loses one member, rehashes onto the other, and "
                        "stays up: bonds down is zero, computed from one leaf still "
                        "forwarding. The same reload on a lone top-of-rack switch would "
                        "put 48 servers offline. The cost is on the counters too: one "
                        "member per bond, 50% capacity, and frames in flight on leaf "
                        "B's links lost."
                    ),
                    expert=(
                        "Every bond drops to one member and rehashes; bonds down is "
                        "zero. A lone ToR would take 48 servers offline. Cost: 50% "
                        "capacity and in-flight frames on B lost."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="One switch goes away, and no bond goes down",
            script=L(
                novice=(
                    "The switches need a software upgrade, and a switch "
                    "has to restart to take one. The switch on the right, "
                    "leaf B, restarts. It has gone dark on the map and its "
                    "cables are dead. Now look at the servers. Each one "
                    "has lost one of its two wires, and each one carries "
                    "on with the other. The bond, which is what the "
                    "server's programs actually use, never went down. The "
                    "band is still lit, because the one switch the servers "
                    "believe in is still there, held up by leaf A alone. "
                    "With a single switch per rack, this same restart "
                    "would have cut off all 48 servers. The price is that "
                    "each server is now on one wire, at half its speed."
                ),
                standard=(
                    "Leaf B, the secondary, reloads into its new image. "
                    "Its server links, uplinks and the VLTi drop together. "
                    "Every bond loses one member, rehashes onto the other, "
                    "and stays up: bonds down is zero, computed from one "
                    "leaf still forwarding. The logical switch is still "
                    "lit because leaf A still answers for it. The same "
                    "reload on a lone top-of-rack switch would put 48 "
                    "servers offline. The cost is on the counters too: "
                    "one member per bond, 50% capacity, and frames in "
                    "flight on leaf B's links lost."
                ),
                expert=(
                    "Secondary reloads: LAGs at one member, zero down "
                    "(single ToR: 48). 50% capacity, in-flight loss only."
                ),
            ),
            camera=rack_frame,
            region_ids=["leaf-a", "logical-switch", *_BONDS, *_SERVERS],
            layer_reveal=_ARRANGEMENTS,
            trace_cursor=7,
            duration_ms=36_000,
        ),
        TourStep(
            id="the-long-half",
            title="Minutes on one switch, with no spare",
            script=L(
                novice=(
                    "This is the slow part, and the honest part. Leaf B "
                    "takes several minutes to start up on its new "
                    "software, about five in this twin. For all of that "
                    "time, leaf A carries the whole rack by itself. Half "
                    "the links up to the spines are gone with leaf B, so "
                    "the rack has half its usual capacity. There is also "
                    "nothing left in reserve. If leaf A broke during "
                    "these minutes, every server really would be cut off. "
                    "That is why this work is done at quiet hours, and why "
                    "a rack like this should be planned to run on half."
                ),
                standard=(
                    "The longest stage: leaf B boots the new version, "
                    "about five minutes here (illustrative). Leaf A alone "
                    "carries the rack on 4,800 Gb/s of server ports and "
                    "2,400 Gb/s of uplink. The redundancy that hides the "
                    "upgrade is what is being spent: until leaf B is "
                    "back, a fault on leaf A is a full outage. The sizing "
                    "rule follows directly. Normal load has to fit in "
                    "half the pair."
                ),
                expert="B boots, about 300 s. N+0 on A at 50%. Size for half.",
            ),
            camera=frame(*_SPINES, "uplinks", *_LEAVES),
            region_ids=[*_SPINES, "uplinks", "leaf-a", "leaf-b"],
            layer_reveal=_ARRANGEMENTS,
            trace_cursor=8,
            duration_ms=28_000,
        ),
        TourStep(
            id="wait-before-returning",
            title="Back, and deliberately not yet working",
            script=L(
                novice=(
                    "Leaf B is awake again and has found leaf A over the "
                    "interconnect and the heartbeat. But it does not "
                    "switch its server cables back on yet. It waits on a "
                    "timer, 90 seconds unless someone changes it. The "
                    "reason is that it started with an empty memory and "
                    "is still copying from leaf A where everything is. If "
                    "it opened its cables now, servers would send it data "
                    "that it could only throw away. So the rack spends "
                    "another minute and a half at half capacity, in "
                    "return for leaf B coming back without dropping "
                    "anything. Ninety seconds is only the setting it "
                    "arrives with. The use-case page works out a better "
                    "one for each hour of the day."
                ),
                standard=(
                    "Leaf B rejoins as secondary on the new version, and "
                    "its delay-restore timer starts: 90 seconds by default "
                    "in OS10. Its server-facing ports stay down while it "
                    "synchronises MAC and ARP tables over the VLTi and its "
                    "routes to the spines converge. A leaf that is up is "
                    "not yet a leaf that is forwarding, so bonds stay at "
                    "one member. The half-capacity window is longer than "
                    "the reload on purpose. The 90 seconds is a default, "
                    "not a requirement: the use-case page prices a timer "
                    "and an hour for this upgrade."
                ),
                expert=(
                    "B rejoins; delay-restore 90 s (default, tunable; see the "
                    "use-case page) holds VLT LAGs down during sync."
                ),
            ),
            camera=pair_frame,
            region_ids=["leaf-a", "vlti", "heartbeat", "leaf-b"],
            layer_reveal=_ARRANGEMENTS,
            trace_cursor=10,
            duration_ms=28_000,
        ),
        TourStep(
            id="whole-again",
            title="Whole again, and one switch left to do",
            script=L(
                novice=(
                    "The timer has run out, leaf B has switched its cables "
                    "back on, and every server has its second wire back. "
                    "Leaf B is running new software, but it still answers "
                    "with the same shared address, so the servers see the "
                    "same single switch they always did. Leaf A gets the "
                    "same treatment next. The result is two numbers. "
                    "Servers cut off during the upgrade: none, where one "
                    "switch per rack would have cut off all 48. Capacity "
                    "while a switch was away: half. Two switches acting as "
                    "one buy the first and cost the second."
                ),
                standard=(
                    "Delay-restore has expired, leaf B's ports are up, and "
                    "all 48 bonds are back to two members at full "
                    "capacity. Leaf A is upgraded next by the same "
                    "sequence; leaf B takes primary when it reloads and "
                    "keeps it. The ledger for one leaf: zero bonds down, "
                    "against 48 servers offline behind a single switch, "
                    "paid for with half the rack's capacity for the "
                    "reload plus delay-restore. This is the top-of-rack "
                    "pair the VxRail twin draws above its nodes."
                ),
                expert="2 members, 100%. Zero bonds down; 50% for the window. Other peer next.",
            ),
            camera=whole_map(anatomy),
            region_ids=_ALL,
            layer_reveal=_BOXES,
            trace_cursor=12,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="s5448f-tour",
        title="Two switches, one partner",
        intro=L(
            novice=(
                "A guided walk through one rack: how two switches come to "
                "look like one, and what happens when one is turned off. "
                "Sit back and watch, or pause and click anything to look "
                "closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk from two S5448F-ON leaves to the one "
                "logical switch their servers see, and through one leaf's "
                "upgrade. Watch it play, or pause and explore; Resume tour "
                "brings the camera back."
            ),
            expert="Narrated VLT pair walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: FabricAnatomy) -> TourResponse:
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
