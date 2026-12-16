"""The failure scenario of ``/api/poweron?scenario=shared-part-fails`` (TI-093).

Pure data, the same rule as ``engine.py``: each row authors the four sled
phases, what has failed and which repair is under way; ``engine.simulate``
derives every number.

What is read and what is assumed (``sources.json`` carries the wording):

* A power supply is hot-swappable (Dell's C6600 Installation and Service
  Manual, "Power supply unit").
* The power distribution board is replaced with the system powered off and
  the supplies out, by a service technician (the same manual).
* The fans are not hot swappable (Dell's C6600 and C6615 Technical Guide), so
  this scenario swaps no fan with the sleds running.
* What a board fault does is in none of those. That it takes power from all
  four sleds is this twin's assumption, and the prose says so. No failure
  rate is published, so none is given.
* No repair duration is modelled. The clock on these steps is order only.
"""

from __future__ import annotations

from .leveling import L
from .models import ScenarioInfo

SHARED_PART = "shared-part-fails"


def _shared_part_rows() -> list[dict]:
    up = ["os", "os", "os", "os"]
    dark = ["off", "off", "off", "off"]
    return [
        dict(
            phase="running", sleds=up, elapsed=3600, repair=None, failed=[],
            label=L(
                standard="Four sleds running, both supplies in",
                novice="All four servers are working, with both power supplies in",
            ),
            description=L(
                novice=(
                    "This story starts where the other one reached its busy "
                    "point: all four sleds, the four separate servers in the "
                    "box, are doing their own work. The question this time is "
                    "not what happens when one of them breaks. It is what "
                    "happens when something they all share breaks. Watch the "
                    "counter called servers down for one repair. It counts how "
                    "many of the four have to stop so that one broken part can "
                    "be changed, and it starts at zero."
                ),
                plain=(
                    "All four sleds are in their operating systems and both "
                    "power supplies are online. This trace breaks two of the "
                    "shared parts in turn, a power supply and then the power "
                    "distribution board, and counts how many sleds each repair "
                    "stops."
                ),
                standard=(
                    "The same four sleds at the same draws as the running step "
                    "of the other trace. This one asks the buyer's other "
                    "question: not what a sled takes with it, but what the "
                    "shared parts take. Two of them fail in turn, a supply and "
                    "then the power distribution board. The counter to watch "
                    "is servers down for one repair, computed from the four "
                    "sled states."
                ),
                technical=(
                    "Baseline: 4x OS, 2x PSU, draws as at the default running "
                    "step. Two plant faults follow, PSU then PDB; "
                    "serversDownForOneRepair is derived from sledPhases."
                ),
                expert=(
                    "4x OS, 2 PSUs. PSU fault, then PDB fault."
                ),
            ),
        ),
        dict(
            phase="supply-fault", sleds=up, elapsed=3660, repair="supply",
            failed=["psu-1"], psus=1, cost=2,
            label=L(
                standard="One supply fails; the other carries all four sleds",
                novice="One power supply breaks, and the other one powers everything",
            ),
            description=L(
                novice=(
                    "One of the two power supplies stops working. Nothing else "
                    "changes. All four servers keep running and each uses the "
                    "same electricity as before, because the second supply "
                    "takes the whole load by itself. It is carrying about "
                    "1,034 watts and is rated for 2,400 watts, both "
                    "illustrative figures. This is what redundancy means: a "
                    "spare that is already switched on. It only works while "
                    "the four servers together ask for less than one supply "
                    "can give."
                ),
                plain=(
                    "Power supply 1 fails. Supply 2 carries the whole "
                    "enclosure, about 1,034 W against a 2,400 W rating "
                    "(illustrative). All four sleds stay in their operating "
                    "systems at the same draw."
                ),
                standard=(
                    "Power supply 1 fails. Supply 2 takes the whole load, "
                    "about 1,034 W against its 2,400 W rating (illustrative), "
                    "and no sled notices: same state, same watts, same lit "
                    "regions. The pair is redundant only because the "
                    "enclosure's draw fits inside one supply."
                ),
                technical=(
                    "PSU 1 lost; psusOnline 1. PSU 2 carries ~1,034 W of "
                    "2,400 W (illustrative). sledPhases and sledWatts "
                    "unchanged; redundancy holds because draw < one PSU."
                ),
                expert=(
                    "PSU 1 out, PSU 2 at ~1,034/2,400 W. Sleds unchanged."
                ),
            ),
        ),
        dict(
            phase="supply-restored", sleds=up, elapsed=3720, repair="supply",
            failed=[],
            label=L(
                standard="The supply is replaced with all four sleds running",
                novice="The broken power supply is changed while everything keeps working",
            ),
            description=L(
                novice=(
                    "A technician unplugs the broken supply's own power cord, "
                    "slides it out of the back of the box and slides a new one "
                    "in. Dell calls the supply hot-swappable, which means "
                    "exactly this: it can be changed with the box running. "
                    "Servers stopped to make this repair: none. The fans are "
                    "different. Dell's guide says they cannot be changed "
                    "while the box is running, so this story does not pretend "
                    "a fan is as easy as a supply."
                ),
                plain=(
                    "The failed supply is pulled and a new one seated while "
                    "the sleds run; Dell's service manual describes the supply "
                    "as hot-swappable. No sled stopped for this repair. The "
                    "fans are not the same: Dell's technical guide says fan "
                    "modules are not hot swappable."
                ),
                standard=(
                    "The failed supply comes out from the rear and a new one "
                    "goes in with all four sleds running: Dell's service "
                    "manual calls the unit a hot-swappable PSU. Servers down "
                    "for this repair: zero. Do not read the same into the "
                    "fans. Dell's C6600 and C6615 technical guide says fan "
                    "modules are not hot swappable."
                ),
                technical=(
                    "Hot swap of PSU 1 (service manual: hot-swappable PSU). "
                    "serversDownForOneRepair 0. Fan modules are not hot "
                    "swappable (technical guide); not covered by this claim."
                ),
                expert=(
                    "PSU hot-swapped; 0 servers down. Fans are not hot swap."
                ),
            ),
        ),
        dict(
            phase="board-fault", sleds=dark, elapsed=3780, repair="board",
            failed=["power-dist"], psus=0, cost=3,
            label=L(
                standard="The power distribution board faults; all four sleds lose power",
                novice="The board that hands out power breaks, and all four servers stop",
            ),
            description=L(
                novice=(
                    "Now the power distribution board breaks. This is the "
                    "circuit board that carries electricity from the two "
                    "supplies to the four sleds, and there is only one of it. "
                    "Two good supplies are no help when the path from them is "
                    "broken. All four servers lose power at once, and their "
                    "small management computers with them. Dell's manual does "
                    "not say what a fault on this board does, so the total "
                    "loss of power shown here is this simulation's "
                    "assumption. No failure rate for the board is published "
                    "and none is given. It is a rare event, and a large one."
                ),
                plain=(
                    "The power distribution board faults. It is the single "
                    "path from both supplies to all four sleds, so all four go "
                    "dark, iDRACs included. That a board fault cuts every sled "
                    "is this twin's assumption; Dell does not say what a fault "
                    "on it does, and publishes no failure rate."
                ),
                standard=(
                    "The power distribution board faults. Redundant supplies "
                    "do not help: the board is the one path from both of them "
                    "to all four sleds. All four lose power together, iDRACs "
                    "included. This is an assumption of the twin, stated "
                    "plainly: the manual says how to replace the board, not "
                    "what its failure does. No failure rate is published and "
                    "none is given. The neighbours-disturbed counter stays at "
                    "zero because it counts what one sled does to another; "
                    "this is the plant, not a neighbour."
                ),
                technical=(
                    "PDB fault (assumed to cut all four sled feeds; "
                    "behaviour undocumented, no published rate). 4x off, "
                    "bmcsUp 0. neighboursDisturbed stays 0: not "
                    "sled-to-sled."
                ),
                expert=(
                    "PDB fault, assumed total: 4x off. Rate unpublished."
                ),
            ),
        ),
        dict(
            phase="board-service", sleds=dark, elapsed=3840, repair="board",
            failed=["power-dist"], psus=0, cost=3,
            label=L(
                standard="Powered off, supplies out: the board comes out",
                novice="The whole box is switched off and the broken board is taken out",
            ),
            description=L(
                novice=(
                    "To change this board the whole box has to be off. Dell's "
                    "manual says to shut the system down, wait for the board "
                    "to lose its stored charge, take out the power supplies, "
                    "unplug the cables and unscrew it, and it says only a "
                    "trained service technician should do this. So even if "
                    "one server could somehow still have run, it would have to "
                    "stop now. All four wait together."
                ),
                plain=(
                    "Dell's manual has the board replaced by a service "
                    "technician with the system powered off: let the board "
                    "discharge, remove the power supplies, disconnect its "
                    "cables, unscrew it. All four sleds stay down for the "
                    "whole job."
                ),
                standard=(
                    "The service manual's procedure: power off the system, "
                    "let the board discharge, remove the power supplies, "
                    "disconnect the cables and lift the board out. It is a "
                    "part for a service technician only. There is no version "
                    "of this repair with a sled left running, whatever the "
                    "fault itself did. How long it takes is not modelled; "
                    "these steps show order only."
                ),
                technical=(
                    "PDB removal: system off, discharge, PSUs out, cables "
                    "off; service technician only (service manual). No "
                    "duration modelled."
                ),
                expert=(
                    "Cold PDB swap, technician only. Order, not duration."
                ),
            ),
        ),
        dict(
            phase="board-restored", sleds=dark, elapsed=3900, repair="board",
            failed=[], psus=0,
            label=L(
                standard="A new board is in; the box is still off",
                novice="The new board is screwed in, with the power still off",
            ),
            description=L(
                novice=(
                    "The new board goes in, its cables are reconnected and "
                    "the power supplies go back. Nothing is running yet. The "
                    "four servers have been off for the whole repair, and "
                    "they still have to start up one by one."
                ),
                plain=(
                    "The replacement board is fitted and reconnected and the "
                    "supplies return. No power is applied yet, so all four "
                    "sleds are still off."
                ),
                standard=(
                    "The replacement board is screwed down, its cables "
                    "reconnected and the supplies refitted. No AC yet: all "
                    "four sleds are still off, and each still owes a boot."
                ),
                technical=(
                    "New PDB fitted, cables and PSUs back, AC not yet "
                    "applied. 4x off."
                ),
                expert=(
                    "PDB replaced; 4x still off."
                ),
            ),
        ),
        dict(
            phase="standby", sleds=["standby"] * 4, elapsed=3960,
            repair="board", failed=[],
            label=L(
                standard="AC back: two supplies, four fans, four iDRACs",
                novice="Power returns and the four management computers wake",
            ),
            description=L(
                novice=(
                    "The power cords go back in. The supplies and fans start, "
                    "and each sled's small management computer wakes. The "
                    "main processors are still off. Each server now has to be "
                    "asked to start, just as on the first day."
                ),
                plain=(
                    "AC returns. Both supplies come up, the fans turn at their "
                    "floor and the four iDRACs boot. All four sleds wait in "
                    "standby to be powered on."
                ),
                standard=(
                    "AC returns: supplies, fans at their floor, four iDRACs "
                    "on standby power. The sleds are where they were on day "
                    "one, each waiting to be powered on. Nothing in the "
                    "enclosure does that for them."
                ),
                technical=(
                    "AC restored: 2 PSUs, fans at floor, 4x iDRAC9; 4x S5."
                ),
                expert=(
                    "Standby: 4x iDRAC, 4x S5."
                ),
            ),
        ),
        dict(
            phase="staggered", sleds=["os", "post", "post", "standby"],
            elapsed=4200, repair="board", failed=[], cost=5,
            label=L(
                standard="Four staggered boots again",
                novice="The four servers start again, each in its own time",
            ),
            description=L(
                novice=(
                    "The servers start one after another as their owners ask. "
                    "The first is working while two are still testing "
                    "themselves and the fourth has not been asked yet. A "
                    "repair to one shared part has cost four separate "
                    "start-ups."
                ),
                plain=(
                    "The sleds are powered on by their own owners: one in its "
                    "operating system, two in self-test, one waiting. The "
                    "repair is not over for the users until the fourth is up."
                ),
                standard=(
                    "Four boots on four clocks, again. Sled 1 is serving, "
                    "sleds 2 and 3 are in POST (power-on self-test), sled 4 "
                    "has not been asked. One board cost four restarts, and "
                    "each sled's owner does their own."
                ),
                technical=(
                    "Unsequenced re-boot: os, post, post, standby."
                ),
                expert=(
                    "os, post, post, standby."
                ),
            ),
        ),
        dict(
            phase="steady", sleds=up, elapsed=4500, repair="board", failed=[],
            label=L(
                standard="Four running: one supply cost no server, one board cost four",
                novice="Everything works again: one repair stopped nothing, the other stopped all four",
            ),
            description=L(
                novice=(
                    "All four servers are back. Compare the two repairs. The "
                    "power supply was changed with everything running: no "
                    "servers down. The board needed the box switched off: "
                    "four servers down. Had these been four separate thin "
                    "servers, each one unit tall with its own board, the same "
                    "board fault would have stopped one of them and left three "
                    "working. That is what sharing costs, set against the rack "
                    "space and power hardware it saves. The list of parts "
                    "that can stop all four is the list of parts they share."
                ),
                plain=(
                    "All four sleds are running again. The supply repair "
                    "stopped no server; the board repair stopped four. On "
                    "four separate 1U servers, each with its own board, the "
                    "same fault would take one. The parts that can take all "
                    "four are the shared ones."
                ),
                standard=(
                    "All four back. Servers down for one repair: none for the "
                    "supply, four for the board. The same board fault on four "
                    "separate 1U servers takes one of them. Things shared "
                    "beyond power and cooling is still zero, which is the "
                    "point: the shared plant is exactly the list of parts "
                    "that can take all four."
                ),
                technical=(
                    "serversDownForOneRepair: PSU 0, PDB 4. Four discrete 1U "
                    "nodes: same PDB fault, 1 down. sharedBeyondPlant 0; the "
                    "plant is the common failure domain."
                ),
                expert=(
                    "PSU 0, PDB 4; four 1U boxes would lose 1."
                ),
            ),
        ),
    ]


SCENARIO_ROWS = {SHARED_PART: _shared_part_rows}

_TITLE = L(
    standard="A shared part fails",
    novice="Something all four servers share breaks",
)
_SUMMARY = L(
    novice=(
        "A power supply breaks and is changed with everything running. Then "
        "the board that hands out power breaks, and all four servers stop."
    ),
    plain=(
        "A supply is swapped with the sleds running; the power distribution "
        "board is swapped with all four off."
    ),
    standard=(
        "A supply is replaced with all four sleds running; a power "
        "distribution board fault takes all four down."
    ),
    technical="Hot PSU swap, then an (assumed total) PDB fault and cold swap.",
    expert="PSU hot swap; PDB cold swap.",
)

INTROS = {
    SHARED_PART: (
        L(
            standard="A sled fault takes one server. What do the shared parts take?",
            novice="One broken server stops one. What does a broken shared part stop?",
        ),
        L(
            novice=(
                "The four servers in this box share power supplies, fans and "
                "the boards between them. This version of the story breaks "
                "two of those shared parts. A power supply is changed while "
                "everything keeps running. Then the board that carries power "
                "to all four breaks, and the box has to be switched off to "
                "change it. The steps show the order of events and not how "
                "long they take."
            ),
            plain=(
                "A power supply fails and is replaced with all four sleds "
                "running. Then the power distribution board fails: all four "
                "lose power and wait for a technician. Steps show order, not "
                "duration."
            ),
            standard=(
                "A supply fails and is hot-swapped; all four sleds keep "
                "running. Then the power distribution board faults, which "
                "this twin assumes takes all four down, and Dell's procedure "
                "replaces it with the system off. The steps are order only: "
                "no repair time is claimed."
            ),
            technical=(
                "PSU fault and hot swap (0 servers down), then PDB fault "
                "(assumed total) and cold swap (4 down). Order only; no "
                "durations, no failure rates."
            ),
            expert="PSU: 0 down. PDB: 4 down.",
        ),
    ),
}


def scenario_infos(run) -> list[ScenarioInfo]:
    """Every scenario with the count its own run ends on. ``run`` is the
    engine's ``simulate``, passed in so this module imports no engine."""
    return [
        ScenarioInfo(
            id=scenario_id,
            title=_TITLE,
            summary=_SUMMARY,
            servers_down_for_one_repair=max(
                s.servers_down_for_one_repair for s in run(scenario_id)
            ),
        )
        for scenario_id in SCENARIO_ROWS
    ]
