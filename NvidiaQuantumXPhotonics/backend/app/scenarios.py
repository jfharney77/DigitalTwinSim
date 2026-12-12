"""Failure scenarios for the co-packaged-optics switch: pure traces beside
the happy path.

``engine.simulate()`` shows a laser module failing in one step, as one of two
prices of the design. This module plays that failure out as its own trace,
under the same rules as the engine: no FastAPI, no IO, no timers, no
randomness, the same ``LightState`` model (extended only with fields that
default to "nothing is wrong") and the same arithmetic functions.
``tests/test_scenarios.py`` runs the engine's purity check against this
module too. Scenario resolution lives in ``main.py``.

The one scenario is ``laser-source-fails``: one of the eighteen external
laser source (ELS) modules stops emitting. What must still hold:

* **The repair is at the faceplate, not inside the chassis.**
  ``repair_at_faceplate`` is true on every step, and no step lights the
  ASIC package, the optical sub-assemblies or the liquid loop.
* **The affected ports are counted.** Eight ports are down from the fault to
  the retrain, ``ports_up + ports_down`` is 144 on every step, and
  ``port_minutes_lost`` is exactly ports down times minutes down.

What is documented and what is this twin's reading:

* NVIDIA's hardware manual (v1.6) documents: eight lasers per module, each
  mapped one-to-one to an MPO connector; replacement at the faceplate with
  the system powered; an extraction jig; scope inspection and cleaning of
  the ELSFP connector on the module and in its cage; at most 30 minutes with
  the slot empty; "Do not attempt to remove, replace, or service the ELS
  module yourself"; and no sparing between lasers.
* The twin's reading: that the eight ports stay dark for the whole wait
  (the manual does not say what happens to ports while a module is out, and
  describes no way for the other lasers to cover); that the switch reports
  which module failed; that the links retrain unaided; which module fails
  (number 7, arbitrary); and every time on the clock, including the
  four-hour wait for service. The pluggable column counts blast radius only:
  a failed twin-port module is two ports, and no outage time is modelled
  for it.
"""

from __future__ import annotations

from .engine import (
    CPO_PATH,
    ELS_MODULES,
    FAILED_ELS,
    LASERS_PER_ELS,
    PLUGGABLE_PATH,
    PORTS,
    cf_lasers,
    electrical_loss_db,
    failure_marks,
    lanes_per_port,
    lasers,
    optics_watts,
    ports_lost,
    repairable_at_faceplate,
    simulate,
    transceivers_in,
)
from .leveling import L
from .models import LightState, Scenario, SourceLink

HEALTHY = "healthy"
LASER_SOURCE_FAILS = "laser-source-fails"

HEALTHY_PHASES = [
    "dark", "power", "light", "serdes", "modulate", "faceplate", "link",
    "ledger", "laserswap", "enginefault", "steady", "resiliency",
]
LASER_SOURCE_FAILS_PHASES = [
    "steady", "laserfault", "located", "servicecall", "extract", "inspect",
    "seat", "relit", "restored",
]

# Which of the 18 modules fails is ``engine.FAILED_ELS`` (7, arbitrary): the
# same module the happy path's laser-swap step darkens on the map.
#: NVIDIA's manual: the slot may not stay empty longer than this.
SLOT_EMPTY_LIMIT_MINUTES = 30

# The clock, in illustrative seconds from the start of the scenario.
T_STEADY = 0
T_FAULT = 60
T_LOCATED = 360
T_SERVICE = 14_760      # four hours after the module was located
T_EXTRACT = 15_060
T_INSPECT = 15_660
T_SEAT = 15_960
T_RELIT = 16_080
T_RESTORED = 16_680

#: Regions the scenario may light: the faceplate, the fibre behind it and the
#: far end. Nothing on the package, and not the liquid loop.
FACEPLATE_SIDE = ["els-bank", "laser-fiber", "mpo", "data-fiber", "far-end"]

SOURCES = [
    SourceLink(
        label=(
            "NVIDIA XDR switch user manual v1.6, FRU Replacements (eight "
            "lasers per ELS, one per MPO connector; replacement through "
            "NVIDIA service)"
        ),
        url="https://networking-docs.nvidia.com/xdrswitcheshw/1.6/fru-replacements",
    ),
    SourceLink(
        label=(
            "NVIDIA XDR switch user manual v1.6, ELS Replacement Procedure "
            "for Q3450-LD Systems (extraction tool, connector inspection "
            "and cleaning, 30-minute limit)"
        ),
        url=(
            "https://networking-docs.nvidia.com/xdrswitcheshw/1.6/"
            "els-replacement-procedure-for-q3450-ld-systems"
        ),
    ),
]


def _minutes(seconds: int) -> int:
    return seconds // 60


def port_minutes(ports_down: int, down_from: int, now: int) -> int:
    """Ports down times whole minutes down, between two clock readings."""
    return ports_down * _minutes(max(0, now - down_from))


def _counters(*, failed: bool, now: int, slot_empty: int = 0) -> dict:
    """Both builds' counters on one step, from the engine's own functions.

    ``failed``: the module is dark (or its links have not retrained yet).
    ``now``: the clock. ``slot_empty``: minutes the slot has stood empty."""
    down = ports_lost(CPO_PATH, "els") if failed else 0
    dark_lasers = LASERS_PER_ELS if failed else 0
    # A failed twin-port module takes its own lanes' lasers with it, one per
    # lane by the engine's assumption: the same eight lasers, two ports.
    cf_down = ports_lost(PLUGGABLE_PATH, "els") if failed else 0
    lost_until = now if failed else T_RELIT
    return dict(
        ports_up=PORTS - down,
        pluggable_transceivers=transceivers_in(CPO_PATH, PORTS),
        cf_pluggable_transceivers=transceivers_in(PLUGGABLE_PATH, PORTS),
        lasers_lit=lasers() - dark_lasers,
        cf_lasers_lit=cf_lasers(PORTS) - cf_down * lanes_per_port(),
        electrical_loss_db=electrical_loss_db(CPO_PATH),
        cf_electrical_loss_db=electrical_loss_db(PLUGGABLE_PATH),
        optics_watts=optics_watts(CPO_PATH, PORTS),
        cf_optics_watts=optics_watts(PLUGGABLE_PATH, PORTS),
        ports_down=down,
        cf_ports_down=cf_down,
        repair_at_faceplate=repairable_at_faceplate(CPO_PATH, "els"),
        elapsed_seconds=now,
        slot_empty_minutes=slot_empty,
        **failure_marks("els" if failed else None),
        port_minutes_lost=(
            0 if now < T_FAULT
            else port_minutes(ports_lost(CPO_PATH, "els"), T_FAULT, lost_until)
        ),
    )


def simulate_laser_source_fails() -> list[LightState]:
    """One external laser source fails and is replaced at the faceplate."""
    n = ports_lost(CPO_PATH, "els")
    cf_n = ports_lost(PLUGGABLE_PATH, "els")
    total = port_minutes(n, T_FAULT, T_RELIT)
    empty = _minutes(T_SEAT - T_EXTRACT)
    return [
        LightState(
            step=0,
            phase="steady",
            label=f"Steady: {PORTS} ports up on {ELS_MODULES} laser modules",
            description=L(
                novice=(
                    "The switch is working. A switch passes data between "
                    "computers, and this one sends it as light along glass "
                    "fibres. The light is made by eighteen laser modules on "
                    "the front of the box, eight lasers in each. Every laser "
                    "feeds one of the switch's 144 ports, the sockets the "
                    "cables plug into. All 144 are carrying data. The next "
                    "step breaks one laser module. Watch two things: how "
                    "many ports stop, and where the repair is done."
                ),
                standard=(
                    "Steady state, some months in. All 144 ports of "
                    "800 Gb/s are up on 144 lasers in 18 external laser "
                    "source modules at the faceplate. NVIDIA's hardware "
                    "manual maps each of a module's eight lasers to one MPO "
                    "connector, so every module stands behind eight ports. "
                    "This scenario fails one module and follows the repair. "
                    "Two things must hold: the affected ports are counted, "
                    "and the repair happens at the faceplate with the "
                    "chassis closed."
                ),
                expert=(
                    "144 up, 18 ELS x 8 lasers, 1 laser per MPO. Next: one "
                    "ELS fails."
                ),
            ),
            active_regions=list(FACEPLATE_SIDE),
            **_counters(failed=False, now=T_STEADY),
        ),
        LightState(
            step=1,
            phase="laserfault",
            label=f"Laser module {FAILED_ELS} goes dark: {n} ports down",
            description=L(
                novice=(
                    "One laser module stops making light. Its eight lasers "
                    "go out together, and each of them was lighting one "
                    f"port, so {n} ports stop at once and "
                    f"{PORTS - n} keep working. On an ordinary switch "
                    "the lasers live inside plug-in transceivers, one "
                    "transceiver for every two ports, so the same broken "
                    f"part would stop {cf_n} ports. Sharing lasers means "
                    "fewer parts that can break, and a bigger hole when one "
                    "does. This twin picked module 7; any of the eighteen "
                    "would do the same."
                ),
                standard=(
                    f"External laser source {FAILED_ELS} stops emitting. "
                    "Its eight lasers are mapped one-to-one to eight MPO "
                    "connectors (NVIDIA's manual), each lighting that "
                    f"port's four lanes, so {n} ports go dark and "
                    f"{PORTS - n} stay up. The same fault in the pluggable "
                    f"build is one twin-port module and {cf_n} ports. The "
                    "manual describes no sparing and no way for the other "
                    "136 lasers to cover, so the twin counts all eight "
                    "ports as down. Which module fails is the twin's "
                    "choice."
                ),
                expert=(
                    f"ELS {FAILED_ELS} dark: 8 lasers, {n} ports (CF "
                    f"{cf_n}). No sparing documented."
                ),
            ),
            active_regions=["els-bank", "laser-fiber", "mpo"],
            failed_els=FAILED_ELS,
            cycle_cost=2,
            **_counters(failed=True, now=T_FAULT),
        ),
        LightState(
            step=2,
            phase="located",
            label=f"Located: module {FAILED_ELS}, eight connectors, nothing else",
            description=L(
                novice=(
                    "Now find the fault. Eight ports went dark at the same "
                    "moment, and those eight are exactly the ones fed by "
                    "one laser module. That pattern points at the module "
                    "and away from the cables and the chips. The other "
                    "seventeen modules are still lit and their ports are "
                    "untouched. The outage counter has started: eight "
                    "ports, five minutes each, is 40 port-minutes so far. "
                    "That the switch names the failed module for you is "
                    "this twin's assumption. The manual does not describe "
                    "the alarm."
                ),
                standard=(
                    f"The dark ports are the eight behind module "
                    f"{FAILED_ELS} and no others: the one-to-one mapping "
                    "makes the pattern unambiguous, and it rules out the "
                    "optical sub-assemblies, whose blast radius is six "
                    "ports on a different grouping. The outage is counted "
                    "from here as ports down times minutes down: 40 "
                    "port-minutes after five minutes. That the switch "
                    "reports the failed module directly is the twin's "
                    "reading, not something taken from the manual."
                ),
                expert=(
                    f"8 dark ports = ELS {FAILED_ELS}'s 8 connectors. Not "
                    "an OSA pattern (6). 40 port-min."
                ),
            ),
            active_regions=["els-bank", "mpo"],
            failed_els=FAILED_ELS,
            **_counters(failed=True, now=T_LOCATED),
        ),
        LightState(
            step=3,
            phase="servicecall",
            label="Service call: the owner does not pull the module",
            description=L(
                novice=(
                    "This is the long wait, and the reason this is not like "
                    "an ordinary switch. With plug-in transceivers, someone "
                    "on site takes a spare from a drawer and swaps it in a "
                    "few minutes. Here NVIDIA's manual tells owners not to "
                    "remove or replace a laser module themselves and to "
                    "call NVIDIA's service people. The lasers are strong "
                    "enough to injure an eye, and the fibre ends must stay "
                    "perfectly clean. So the eight ports stay dark until "
                    "the technician arrives. This twin puts that at four "
                    "hours, which is a guess. The switch keeps running on "
                    "its other 136 ports, and nobody opens the box."
                ),
                standard=(
                    "The long stage. The manual's FRU page says: \"Do not "
                    "attempt to remove, replace, or service the ELS module "
                    "yourself\", and sends owners to an NVIDIA service "
                    "representative; the lasers are Class 4. So the repair "
                    "waits for a person, not for a spare. The twin holds "
                    "the eight ports down for the whole wait, which it "
                    "sets at four hours: both are the twin's reading, "
                    "because the manual does not say what the ports do "
                    "while a module is dark and gives no response time. "
                    "The switch stays in service on 136 ports. The chassis "
                    "stays closed and the coolant stays in."
                ),
                expert=(
                    "Manual: no owner service of ELS; NVIDIA rep. 8 ports "
                    "down through a 4 h wait (twin's figure)."
                ),
            ),
            active_regions=["els-bank"],
            failed_els=FAILED_ELS,
            cycle_cost=6,
            **_counters(failed=True, now=T_SERVICE),
        ),
        LightState(
            step=4,
            phase="extract",
            label="Module pulled at the faceplate, system powered",
            description=L(
                novice=(
                    "The technician arrives and works at the front of the "
                    "switch. The switch stays switched on, and the other "
                    "seventeen laser modules keep their ports running. A "
                    "special pulling tool releases the failed module from "
                    "its slot. From this moment a second clock runs: "
                    "NVIDIA's manual allows the slot to stand empty for no "
                    "more than 30 minutes. Notice what has not happened. "
                    "No cover came off, no coolant was drained, and "
                    "nothing near the switch chips was touched."
                ),
                standard=(
                    "The service technician releases the module with the "
                    "manual's extraction jig and draws it out of the "
                    "faceplate. The system stays powered, as the procedure "
                    "allows, and the other 17 modules keep 136 ports up. "
                    "The slot-empty clock starts: the manual allows at "
                    f"most {SLOT_EMPTY_LIMIT_MINUTES} minutes without a "
                    "module in the cage. Nothing on the ASIC package is "
                    "reached, and the liquid loop is not opened."
                ),
                expert=(
                    "ELS extracted with the jig, system powered. Slot "
                    f"empty: limit {SLOT_EMPTY_LIMIT_MINUTES} min."
                ),
            ),
            active_regions=["els-bank", "laser-fiber"],
            failed_els=FAILED_ELS,
            cycle_cost=2,
            **_counters(failed=True, now=T_EXTRACT, slot_empty=0),
        ),
        LightState(
            step=5,
            phase="inspect",
            label="Fibre connector scoped and cleaned, slot empty 10 minutes",
            description=L(
                novice=(
                    "Before the new module goes in, the technician looks at "
                    "the fibre connector with a small microscope and cleans "
                    "it, both on the new module and inside the empty slot. "
                    "A speck of dust on a fibre end can block or scatter "
                    "the light, and at this laser power it can burn onto "
                    "the glass. This is the careful part of the job, and "
                    "it is why the swap is not as quick as changing a "
                    "transceiver. The slot has been empty for ten minutes "
                    "of the thirty allowed."
                ),
                standard=(
                    "The manual's procedure inspects the ELSFP fibre "
                    "connector with a scope and cleans it, on the module "
                    "and in the cage, before anything is seated. This is "
                    "what separates the job from a transceiver swap: the "
                    "optical interface is exposed and has to be proven "
                    "clean. The slot has stood empty for 10 of its "
                    f"{SLOT_EMPTY_LIMIT_MINUTES} minutes. The ten minutes "
                    "are the twin's; the limit is the manual's."
                ),
                expert=(
                    "ELSFP connector scoped and cleaned, module and cage. "
                    f"Slot empty 10 / {SLOT_EMPTY_LIMIT_MINUTES} min."
                ),
            ),
            active_regions=["els-bank", "laser-fiber"],
            failed_els=FAILED_ELS,
            cycle_cost=2,
            **_counters(
                failed=True, now=T_INSPECT,
                slot_empty=_minutes(T_INSPECT - T_EXTRACT),
            ),
        ),
        LightState(
            step=6,
            phase="seat",
            label=f"Replacement seated: slot empty {empty} minutes of 30",
            description=L(
                novice=(
                    "The new laser module slides into the slot and locks. "
                    f"The slot was empty for {empty} minutes, half of "
                    "what the manual allows. The module's eight lasers "
                    "have not been switched on yet, so the eight ports are "
                    "still dark and the outage counter is still running. "
                    "Everything so far has happened at the front panel, "
                    "within arm's reach, with the switch running."
                ),
                standard=(
                    "The replacement module is seated in the cage. The "
                    f"slot stood empty for {empty} minutes against a "
                    f"limit of {SLOT_EMPTY_LIMIT_MINUTES}. Its lasers are "
                    "not yet emitting, so the count is still 136 lasers "
                    "lit and eight ports down. The whole repair has been a "
                    "faceplate job on a powered system."
                ),
                expert=(
                    f"New ELS seated. Slot empty {empty} / "
                    f"{SLOT_EMPTY_LIMIT_MINUTES} min. Lasers not yet on."
                ),
            ),
            active_regions=["els-bank", "laser-fiber"],
            failed_els=FAILED_ELS,
            **_counters(failed=True, now=T_SEAT, slot_empty=empty),
        ),
        LightState(
            step=7,
            phase="relit",
            label=f"Lasers on, {n} links retrain: {PORTS} ports up",
            description=L(
                novice=(
                    "The new module's eight lasers switch on, light reaches "
                    "the eight ports again, and each port greets the "
                    "machine at the far end of its cable and starts "
                    "carrying data. All 144 ports are up. The outage "
                    f"counter stops at {total:,} port-minutes: eight "
                    "ports, each dark for 267 minutes. Nearly all of that "
                    "was the wait for the technician, not the repair."
                ),
                standard=(
                    "The new module's eight lasers come on and the eight "
                    "links retrain: 144 lasers lit, 144 ports up. The "
                    f"outage closes at {total:,} port-minutes, eight "
                    "ports for 267 minutes. Of those minutes 240 were the "
                    "wait for service and 22 were work at the faceplate. "
                    "That the links come back unaided is the twin's "
                    "reading."
                ),
                expert=(
                    f"8 lasers on, 8 links retrain. 144 up. {total:,} "
                    "port-min lost, 240 of 267 min waiting."
                ),
            ),
            active_regions=list(FACEPLATE_SIDE),
            cycle_cost=2,
            **_counters(failed=False, now=T_RELIT, slot_empty=empty),
        ),
        LightState(
            step=8,
            phase="restored",
            label="Restored: the chassis was never opened",
            description=L(
                novice=(
                    "Back to normal. Add up what this fault cost. Eight "
                    "ports were dark, four times as many as one broken "
                    "transceiver would take on an ordinary switch. The fix "
                    "needed NVIDIA's technician and special tools, so the "
                    "wait was hours. But the fix was at the front, the "
                    "switch never stopped, and nobody had to open a sealed "
                    "box full of coolant. That last part is why NVIDIA put "
                    "the lasers on the front: they are the parts most "
                    "likely to fail. The main trace shows the other fault, "
                    "the one that cannot be fixed from the front."
                ),
                standard=(
                    "Restored. The fault cost eight ports, against two "
                    f"for a pluggable module, and {total:,} port-minutes, "
                    "most of them spent waiting for a service call the "
                    "manual requires. It did not cost a chassis repair: "
                    "every step was a faceplate step, the system stayed "
                    "powered, and the coolant loop was never opened. That "
                    "is the design's bet: the lasers, the part most "
                    "likely to fail, stay a replaceable unit at the "
                    "faceplate. "
                    "The happy path's sub-assembly fault is the case the "
                    "bet does not cover."
                ),
                expert=(
                    f"Restored. 8 ports (CF 2), {total:,} port-min, "
                    "faceplate only, chassis closed."
                ),
            ),
            active_regions=list(FACEPLATE_SIDE),
            **_counters(failed=False, now=T_RESTORED, slot_empty=empty),
        ),
    ]


SCENARIOS: list[Scenario] = [
    Scenario(
        id=HEALTHY,
        name="One bit out through a port",
        summary=L(
            novice=(
                "Follow one bit of data out of the switch as light, then "
                "see what the design saves and what it costs."
            ),
            standard=(
                "Bring-up along one lane, the power and loss ledger, and "
                "the two failures that price the design."
            ),
            expert="Bring-up, ledger, ELS and OSA faults.",
        ),
        phases=HEALTHY_PHASES,
    ),
    Scenario(
        id=LASER_SOURCE_FAILS,
        name="A laser source fails",
        summary=L(
            novice=(
                "One of the eighteen laser modules on the front stops "
                "making light. Eight ports go dark, and the repair is done "
                "from the front with the switch running."
            ),
            standard=(
                "One external laser source fails: eight ports down, a "
                "service call, and a faceplate replacement on a powered "
                "system."
            ),
            expert="One ELS fails: 8 ports, faceplate repair, chassis closed.",
        ),
        intro=L(
            novice=(
                "This trace breaks one part on purpose. The switch makes "
                "its light in eighteen laser modules on its front panel, "
                "and here one of them fails. Watch the telemetry on the "
                "right. Eight ports go dark at once, and a counter adds up "
                "how long they stay dark. Then watch where the repair "
                "happens: at the front of the switch, with the switch "
                "still running and its sealed, liquid-cooled inside never "
                "opened. The wait for NVIDIA's technician is the longest "
                "step. The numbers of ports and the 30-minute rule come "
                "from NVIDIA's manual. The times on the clock are made up "
                "for this twin."
            ),
            standard=(
                "One external laser source fails, and the trace follows "
                "the repair. Two things must hold. The affected ports are "
                "counted: eight down from the fault to the retrain, and "
                "the outage totalled in port-minutes. And the repair is at "
                "the faceplate, with the system powered and the chassis "
                "closed. Documented in NVIDIA's hardware manual: eight "
                "lasers per module, one per MPO connector; replacement "
                "with an extraction tool, a scope inspection and cleaning; "
                "at most 30 minutes with the slot empty; and that owners "
                "must leave the job to NVIDIA service. This twin's "
                "reading: that the eight ports stay dark throughout, which "
                "module fails, and every time on the clock."
            ),
            expert=(
                "One ELS fails. Invariants: 8 ports counted, faceplate "
                "repair, chassis closed. Manual: 1 laser per MPO, jig, "
                "scope, 30 min, NVIDIA service. Twin: timings, no sparing."
            ),
        ),
        telemetry_note=L(
            novice=(
                "Port-minutes are ports that are dark multiplied by the "
                "minutes they stay dark. The pluggable column shows only "
                "how many ports the same broken part would take there, "
                "which is two. It does not time that repair. The 30-minute "
                "limit for an empty slot is from NVIDIA's manual; the "
                "minutes shown against it are this twin's."
            ),
            standard=(
                "Port-minutes lost is ports down times minutes down, from "
                "the fault to the retrain. The pluggable column is blast "
                "radius only (one twin-port module, two ports); no outage "
                "time is modelled for it. The slot-empty limit is the "
                "manual's; the minutes against it and every other time "
                "are illustrative."
            ),
            expert=(
                "Port-minutes = ports down x minutes down. Pluggable "
                "column: blast radius only. Times illustrative; 30 min "
                "limit is the manual's."
            ),
        ),
        playback_hint=L(
            novice=(
                "Press Step to walk through the repair one event at a "
                "time. The wait for the technician stays on screen "
                "longest."
            ),
            standard=(
                "The trace is fixed and computed by the backend. The "
                "service call is the longest stage."
            ),
            expert="Fixed trace. Longest stage: the service call.",
        ),
        phases=LASER_SOURCE_FAILS_PHASES,
        sources=SOURCES,
    ),
]

SCENARIO_TITLES = {
    LASER_SOURCE_FAILS: L(
        novice="What happens when one of the lasers on the front breaks",
        standard="A laser source fails, and the chassis stays closed",
        expert="ELS fault: 8 ports, faceplate FRU",
    ),
}

TRACES = {
    HEALTHY: simulate,
    LASER_SOURCE_FAILS: simulate_laser_source_fails,
}
