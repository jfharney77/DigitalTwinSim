"""The narrated tour of SmartFabric Manager for SONiC — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats that
start on the whole map, walk down the manager's column from blueprint to
derived configuration, cross the management network to the switches, stop
on the cabling validation that catches a crossed pair, and come back out
once the fabric carries traffic. The frontend player owns the clock; nothing
here knows about time, IO or the web (AST-checked in ``tests/test_tour.py``,
the same rule as ``engine.py``).

The signature beat is ``checked-before-pushed``: the manager has read every
fabric port, compared all eight links with the blueprint, found two crossed,
and pushed nothing. Every claim the scripts make is one the engine, the
anatomy or ``tests/test_engine.py`` already makes; the trace index named in
each beat is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``FabricAnatomy`` is unchanged:

    0  the manager and the management network
    1  the fabric: spines, leaves and racks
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
from .models import FabricAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "checked-before-pushed"

_MANAGER = 0
_FABRIC = 1

_FABRIC_KINDS = {"spine", "leaf", "endpoint"}
_SPINES = ["spine-1", "spine-2"]
_LEAVES = ["leaf-1", "leaf-2", "leaf-3", "leaf-4"]
_SWITCHES = [*_SPINES, *_LEAVES]
_RACKS = ["rack-1", "rack-2", "rack-3", "rack-4"]


def layer_map(anatomy: FabricAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    return {
        r.id: (_FABRIC if r.kind in _FABRIC_KINDS else _MANAGER)
        for r in anatomy.regions
    }


def build_tour(anatomy: FabricAnatomy) -> Tour:
    """The SmartFabric Manager tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="manager-beside-the-fabric",
            title="A manager beside a fabric",
            script=L(
                novice=(
                    "This map has two halves. On the right is a small "
                    "network: two switches at the top called spines, four "
                    "below them called leaves, and under each leaf a rack "
                    "of servers. The lines between spines and leaves are "
                    "cables, eight of them. On the left is a column of "
                    "boxes. Together they are one program, SmartFabric "
                    "Manager, which will set this network up. The thin "
                    "strip between the halves is a separate network used "
                    "only to manage the switches. Notice that the program "
                    "is beside the network. Nothing on the left sits "
                    "between a spine and a leaf. Right now the switches "
                    "have no settings at all."
                ),
                standard=(
                    "SmartFabric Manager for SONiC on the left, the fabric "
                    "it will build on the right: two spines, four leaves, "
                    "eight links, four GPU racks. The manager is a virtual "
                    "appliance, drawn as a column in the order it works: "
                    "blueprints, intent, derived configuration, validation, "
                    "deployment, monitoring. The strip between the halves "
                    "is the out-of-band management network, its only road "
                    "to a switch. Nothing of the manager lies between a "
                    "spine and a leaf. The switches are racked, cabled and "
                    "blank."
                ),
                expert=(
                    "Manager pipeline left, OOB strip, 2x4 Clos and racks "
                    "right. Controller off-path. Switches unconfigured."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_MANAGER,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="nine-values",
            title="Nine values, none of them for a switch",
            script=L(
                novice=(
                    "A person has picked a blueprint, which is a "
                    "ready-made design for a network, and made a copy "
                    "sized for this site. The copy includes the wiring "
                    "plan: exactly which socket connects to which. Then "
                    "the person filled in nine blanks, such as the "
                    "network's name and a few numbers the switches use to "
                    "identify themselves. That is all the typing a human "
                    "does. Look at what the nine values are about. They "
                    "describe the network as a whole. Not one of them is "
                    "a setting for a particular switch."
                ),
                standard=(
                    "The operator has copied a built-in GPU back-end "
                    "blueprint into a user-defined one, two spines by "
                    "four leaves, and created an infrastructure from it "
                    "with nine values: name, type, counts, AS numbers, a "
                    "loopback pool, NTP and DNS. Dell's guide says an "
                    "edited blueprint becomes user-defined and the "
                    "original is kept. The blueprint carries the wiring "
                    "plan. None of the nine values is addressed to a "
                    "device; together with the blueprint they are what "
                    "this twin calls the intent."
                ),
                expert=(
                    "User-defined 2x4 blueprint + 9 fabric-wide values = "
                    "intent. No per-switch input."
                ),
            ),
            camera=frame("blueprint-builtin", "blueprint-user", "intent", pad=3.0),
            region_ids=["blueprint-user", "intent"],
            layer_reveal=_MANAGER,
            trace_cursor=2,
            duration_ms=24_000,
        ),
        TourStep(
            id="ninety-lines-derived",
            title="Ninety lines nobody typed",
            script=L(
                novice=(
                    "Now the program does the tedious part. From the nine "
                    "values and the blueprint it works out the settings "
                    "for all six switches: ninety lines. Each switch gets "
                    "its own name and address, and a pair of lines for "
                    "every cable the blueprint says it has. Typed by "
                    "hand, this is where mistakes come from, because one "
                    "switch's settings differ from the next one's in only "
                    "a few numbers. Here no one types them. But notice "
                    "the catch. The settings assume every cable is where "
                    "the blueprint says. Nothing has been sent yet."
                ),
                standard=(
                    "The manager derives every switch's configuration "
                    "from the intent and the wiring plan: 17 lines per "
                    "spine, 14 per leaf, 90 in all from nine inputs. For "
                    "a GPU fabric Dell says SFM adds RoCEv2, the PFC "
                    "watchdog and dynamic load balancing by default. The "
                    "lines shown are illustrative pseudo-configuration. "
                    "Each port stanza names the neighbour the blueprint "
                    "expects, so the derivation is only as good as the "
                    "cabling. Lines pushed: zero."
                ),
                expert=(
                    "9 inputs -> 90 derived lines. Port stanzas assume "
                    "blueprint cabling. 0 pushed."
                ),
            ),
            camera=frame("intent", "derive", "validate", pad=3.0),
            region_ids=["intent", "derive"],
            layer_reveal=_MANAGER,
            trace_cursor=3,
            duration_ms=24_000,
        ),
        TourStep(
            id="found-over-the-management-network",
            title="Found over the management network",
            script=L(
                novice=(
                    "The program reaches out to the switches over the "
                    "strip in the middle. That strip is a separate "
                    "network plugged into a special management socket on "
                    "each switch. It carries instructions and readings "
                    "and none of the servers' data. See how far it "
                    "goes: it touches both spines and all four leaves and "
                    "stops above the racks. All six switches answer. The "
                    "program now knows they exist. It still has no idea "
                    "how they are cabled to one another."
                ),
                standard=(
                    "Discovery. The manager finds all six switches over "
                    "the out-of-band network and adds them to its "
                    "inventory; Dell's spec sheet also lists zero-touch "
                    "provisioning, where a new switch pulls its image and "
                    "first settings from the network. The strip spans "
                    "both switch tiers and stops above the racks: servers "
                    "are taken from the blueprint, not discovered. An "
                    "inventory says what exists. Every link is still "
                    "unread."
                ),
                expert="6/6 discovered over OOB. Inventory only; links unread.",
            ),
            camera=whole_map(anatomy),
            region_ids=["validate", "oob", *_SWITCHES],
            layer_reveal=_FABRIC,
            trace_cursor=4,
            duration_ms=22_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Suppose two cables had been swapped between two of the "
                        "leaf switches, and the settings were sent out to the "
                        "switches anyway. What do you think the person running the "
                        "network would see?"
                    ),
                    standard=(
                        "Suppose two uplinks were crossed between two leaves and "
                        "the derived configuration were pushed anyway. What would "
                        "the operator see?"
                    ),
                    expert=(
                        "Two uplinks crossed, config pushed regardless. Operator "
                        "sees?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "The connections on those two cables would fail to "
                            "start, so the mistake would show up straight away"
                        ),
                        standard=(
                            "The sessions on those two links would fail, so the "
                            "miswire would show at once"
                        ),
                        expert=(
                            "Sessions down on the two links"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "The two switches would refuse the settings, because "
                            "the settings name a different neighbour"
                        ),
                        standard=(
                            "The two leaves would reject the configuration that "
                            "names another neighbour"
                        ),
                        expert=(
                            "Leaves reject the config"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "Nothing wrong. The connections would come up on those "
                            "cables and the network would look healthy"
                        ),
                        standard=(
                            "Nothing wrong: the sessions would come up on those "
                            "cables and the fabric would look healthy"
                        ),
                        expert=(
                            "Nothing; sessions would come up, fabric looks healthy"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The manager reads what is on the other end of every cable "
                        "and compares all eight with the plan. Six match. Two are "
                        "swapped, which leaves two leaf switches each with both of "
                        "their upward cables going to the same spine switch. The "
                        "connections would come up on those cables all the same, so "
                        "the network would look fine until that spine failed. This "
                        "is why the check comes before anything is sent. The gate "
                        "stays shut and nothing is pushed."
                    ),
                    standard=(
                        "The manager reads the neighbour on every fabric port and "
                        "compares eight links with the blueprint. Six match and two "
                        "are crossed, leaving two leaves each with both uplinks on "
                        "one spine. The derived sessions would come up on those "
                        "cables, so the fabric would look healthy until a spine "
                        "failed. The gate stays shut and nothing is pushed."
                    ),
                    expert=(
                        "Eight links read, two crossed. Derived sessions would come "
                        "up on them, hiding single-spine leaves. Gate shut, zero "
                        "lines pushed."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Checked before anything is pushed",
            script=L(
                novice=(
                    "This is the moment that matters. Before sending any "
                    "settings, the program asks every switch what is "
                    "plugged into each of its sockets, and compares the "
                    "answers with the blueprint. Six cables are right. "
                    "Two are drawn dashed in red: they were swapped "
                    "between racks three and four. Leaf three ended up "
                    "connected twice to the first spine and not at all "
                    "to the second. The network would still have "
                    "appeared to work. But if one spine failed, a whole "
                    "rack of servers would have gone dark. So the program "
                    "stops. Settings sent so far: none. This is also the "
                    "slowest step, because it reads every switch."
                ),
                standard=(
                    "Cabling validation, and the reason the fabric is "
                    "declared. The manager reads the neighbour on every "
                    "fabric port and compares eight links with the "
                    "blueprint. Six match; two are crossed between leaves "
                    "3 and 4, leaving each with both uplinks on one "
                    "spine. The derived sessions would have come up on "
                    "those cables, so the fabric would have looked "
                    "healthy until a spine failed. The gate stays shut: "
                    "zero lines pushed, zero miscabled links in service. "
                    "It is the longest stage, the only one that reads "
                    "every port from cold. Dell lists network cabling "
                    "validation; the mechanism and the hard gate are "
                    "this twin's reading."
                ),
                expert=(
                    "8 links read vs blueprint: 6 match, 2 crossed, two "
                    "leaves single-homed. Gate shut, 0 pushed."
                ),
            ),
            camera=frame("blueprint-user", "validate", "oob", *_SWITCHES, pad=2.0),
            region_ids=["blueprint-user", "validate", "oob", *_SWITCHES],
            layer_reveal=_FABRIC,
            trace_cursor=5,
            duration_ms=36_000,
        ),
        TourStep(
            id="software-cannot-move-a-cable",
            title="What software cannot do",
            script=L(
                novice=(
                    "The program knows which two cables are wrong and "
                    "where they belong. It cannot fix them, because it "
                    "has no hands. A technician walks to the racks and "
                    "swaps the two cable ends. Only the two leaf switches "
                    "are lit; no part of the program is. Now look at the "
                    "numbers. The cables are right, yet the program "
                    "still counts two wrong links. It has not looked "
                    "again, so it does not know, and it still refuses to "
                    "send settings. A repair it has not seen for itself "
                    "does not count. The recabling plan below the table "
                    "starts at leaf 3's second port. Either cable could go "
                    "first: both ways, every leaf keeps at least one cable "
                    "to a spine the whole time."
                ),
                standard=(
                    "A technician moves two cable ends, at leaves 3 and "
                    "4: the one manual act after the intent, and one no "
                    "controller can take over. The cabling now matches "
                    "the blueprint, but the manager's count of "
                    "mismatches is still 2, because that count comes "
                    "from its last reading. The report is stale and the "
                    "gate stays shut. The OpenManage Enterprise twin "
                    "makes the same point about firmware: a finished job "
                    "is a claim until it is read back. The recabling plan "
                    "starts at l3-s2: the two ends are one cycle, and "
                    "either start keeps every leaf on at least one uplink, "
                    "so the tie goes to blueprint order."
                ),
                expert=(
                    "2 cable ends moved by hand. Cabling correct, reading stale, gate shut. "
                    "Plan: one 2-cycle from l3-s2, 1 swap, no leaf dark."
                ),
            ),
            camera=frame("leaf-3", "leaf-4", *_SPINES, pad=3.0),
            region_ids=["leaf-3", "leaf-4"],
            layer_reveal=_FABRIC,
            trace_cursor=6,
            duration_ms=24_000,
        ),
        TourStep(
            id="read-again-then-pushed",
            title="Read again, then pushed",
            script=L(
                novice=(
                    "The program checked all eight cables a second time, "
                    "and all eight agreed with the blueprint. Only then "
                    "did it open the gate. Now it is sending each switch "
                    "its settings over the management strip. Ninety "
                    "lines were worked out earlier and ninety lines "
                    "arrive, the same ones. In the table below, the "
                    "column for lines typed by a person reads zero for "
                    "every switch. Nobody logged in to a switch at any "
                    "point. The cables have settings on both ends now, "
                    "though the switches have not yet started "
                    "exchanging routes."
                ),
                standard=(
                    "The validation was re-run on a fresh reading of all "
                    "eight links, passed, and opened the gate. The "
                    "manager now pushes each switch the configuration "
                    "derived for it. The ledger closes: 90 lines "
                    "derived, 90 pushed, none typed, so the count of "
                    "switches configured by hand is 0, a value the data "
                    "model enforces. The engine's push refuses on a "
                    "failed reading and on a stale one, and the tests "
                    "try both."
                ),
                expert="Revalidated 8/8, gate open. 90/90 lines pushed, 0 typed.",
            ),
            camera=whole_map(anatomy),
            region_ids=["derive", "deploy", "oob", *_SWITCHES],
            layer_reveal=_FABRIC,
            trace_cursor=8,
            duration_ms=26_000,
        ),
        TourStep(
            id="built-and-not-in-it",
            title="Built by the manager, and not through it",
            script=L(
                novice=(
                    "The switches have agreed on routes and the four "
                    "racks can reach each other. Look at what is lit: "
                    "the spines, the leaves and the racks. Nothing on "
                    "the left, and not the management strip. Data from a "
                    "server goes up to its leaf, across a spine, and "
                    "down to another rack. The program that built all "
                    "this is not on that route and never was. Every "
                    "cable now carrying data is one it checked, so the "
                    "count of wrong cables carrying traffic is zero. "
                    "Either spine could fail and no rack would be cut "
                    "off."
                ),
                standard=(
                    "Sessions are up on all eight links and traffic "
                    "flows rack, leaf, spine, leaf, rack. No manager "
                    "region is lit and neither is the management "
                    "network. The count of miscabled links carrying "
                    "traffic is 0, computed from the link table; the "
                    "engine's counterfactual, a push with no validation, "
                    "makes it 2 with every session up. Each leaf reaches "
                    "both spines. The Z9964F twin draws this manager as "
                    "one small box beside its spines for the same "
                    "reason; the Quantum-X800 twin's subnet manager is "
                    "the InfiniBand relative, programming routes and "
                    "then leaving the data path."
                ),
                expert="8/8 sessions, 8 links in service, 0 miscabled. Controller dark and off-path.",
            ),
            camera=frame(*_SWITCHES, *_RACKS, pad=2.0),
            region_ids=[*_SWITCHES, *_RACKS],
            layer_reveal=_FABRIC,
            trace_cursor=9,
            duration_ms=26_000,
        ),
        TourStep(
            id="the-intent-stays",
            title="The intent stays",
            script=L(
                novice=(
                    "The network is running, and the program goes back "
                    "to watching it from the side. It keeps the "
                    "blueprint and the nine values. That matters later. "
                    "If a switch dies, the program can work out the same "
                    "settings again for the replacement. If another "
                    "site needs the same network, the same blueprint "
                    "can be used. The tally for this one: nine values "
                    "typed, two cable ends moved by a person, no switch "
                    "set up by hand, and no wrong cable ever put to "
                    "work. The network size and the timings here are "
                    "made up for illustration."
                ),
                standard=(
                    "The manager monitors the running fabric over the "
                    "management network and keeps the intent. That "
                    "record is what lets it restore a failed switch's "
                    "configuration onto a replacement, upgrade the "
                    "fabric with rollback, and deploy the same blueprint "
                    "at another site, all features on Dell's spec sheet. "
                    "Totals: 9 values stated, 2 cable ends moved, 0 "
                    "switches configured by hand, 0 miscabled links in "
                    "service. Dell announced AI Factory and OpenManage "
                    "Enterprise integration for the first half of 2026; "
                    "this twin does not model them. Fabric and timings "
                    "are illustrative."
                ),
                expert="Steady. 9 inputs, 2 cable moves, 0 by hand, 0 miscabled in service. Intent retained.",
            ),
            camera=whole_map(anatomy),
            region_ids=["monitor", "oob", *_SWITCHES, *_RACKS],
            layer_reveal=_MANAGER,
            trace_cursor=10,
            duration_ms=24_000,
        ),
    ]

    return Tour(
        id="smartfabric-manager-tour",
        title="A fabric declared, checked, then built",
        intro=L(
            novice=(
                "A guided walk through the building of one small network, "
                "from a design on a screen to switches carrying data, "
                "narrated beat by beat. Sit back and watch, or pause and "
                "click anything to look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through one fabric intent's life on "
                "SmartFabric Manager for SONiC. Watch it play, or pause "
                "and explore; Resume tour brings the camera back."
            ),
            expert="Narrated intent-lifecycle walk-through. Pause to explore; resume restores framing.",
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
