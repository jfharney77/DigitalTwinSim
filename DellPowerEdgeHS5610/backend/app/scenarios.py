"""The service stories on offer, and the prose around the psu-fails one."""

from __future__ import annotations

from .engine import PSU_FAILS
from .leveling import L
from .models import ScenarioInfo

SCENARIOS = [
    ScenarioInfo(
        id="baseline",
        name="A memory stick fails",
        summary=L(
            novice=(
                "The first story: a memory stick has to be replaced, which "
                "means switching the server off in either build."
            ),
            plain="A memory stick is replaced. Both builds switch the server off.",
            standard="The DIMM replacement: both builds power down, and only one walks round the back.",
            technical="DIMM swap: powered-off repair in both builds.",
            expert="DIMM swap, both off.",
        ),
    ),
    ScenarioInfo(
        id=PSU_FAILS,
        name="A power supply fails",
        summary=L(
            novice=(
                "A power supply at the back of the server fails. It can be "
                "swapped with the server running, but only from behind."
            ),
            plain="A rear power supply fails. It can be swapped live, from behind.",
            standard="A rear PSU fails: hot-swappable from the hot aisle, or an outage from the cold one.",
            technical="Rear PSU fault: live swap from the rear, or powered-off from the front.",
            expert="PSU swap: entry or outage.",
        ),
    ),
]

PSU_INTRO_TITLE = "A power supply fails at the back"
PSU_INTRO = L(
    novice=(
        "The special rails were meant to keep the technician out of the hot "
        "aisle. A failed power supply tests that, because the supply is at the "
        "back of the server and can be changed while the server runs. Three "
        "technicians try it: one with the ordinary server, and two with the "
        "cold-aisle server, one who walks round and one who refuses to."
    ),
    plain=(
        "A power supply sits at the back and can be changed with the server "
        "running. With the cold-aisle build you must choose: walk into the hot "
        "aisle after all, or switch the server off to avoid it."
    ),
    standard=(
        "A power supply is hot-swappable and sits at the back. With front-side "
        "service the operator chooses between walking into the hot aisle "
        "anyway and taking the server down to avoid it. A rear-I/O server "
        "swaps it live."
    ),
    technical=(
        "Rear-mounted redundant PSUs: live replacement needs rear access. The "
        "cold-aisle build trades one hot-aisle entry against an outage."
    ),
    expert="Rear PSUs: cold-aisle build pays an entry or an outage.",
)

PSU_ASSUMPTIONS = [
    L(
        novice=(
            "The twin assumes the extra bracket on the special rails leaves "
            "enough room to pull a supply out from behind. Dell's pages that "
            "were read do not say either way."
        ),
        standard=(
            "Assumed: the rail's power pass-through bracket does not block a "
            "supply being pulled from the hot aisle. Neither Dell's rail "
            "article nor the manual's removal page says."
        ),
        expert="Assumed: bracket does not obstruct PSU withdrawal (unstated).",
    ),
    L(
        novice=(
            "The twin assumes either supply alone can power the whole server. "
            "With the 800 watts used here, the smallest supply Dell lists, "
            "700 watts, could not."
        ),
        standard=(
            "Assumed: a redundant pair in which each supply carries the whole "
            "load. At the twin's 800 W that rules out the 700 W option."
        ),
        expert="Assumed 1+1 at 800 W (excludes the 700 W option).",
    ),
    L(
        novice=(
            "All the minutes are the twin's guesses, and so is the idea that "
            "the server is down from the moment it is switched off until it "
            "has started again."
        ),
        standard="All minutes are estimates. Downtime runs from shutdown to back in service.",
        expert="Minutes are estimates.",
    ),
]
