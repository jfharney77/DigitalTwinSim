"""Failure scenario: one module is not seated, and the mate check finds it.

A second pure trace over the same tray map and the same connection ledger
as ``engine.simulate()``. The first three steps are the happy path's own
(kit, manifold and midplane assembly, superchips). Then the front bays are
filled with one bay module pushed in short of its connectors, so neither
its IO mate nor its liquid mate is made. The whole-tray check
finds one module missing and stops, the tray is held on the bench, the
module is pulled and pushed home, and the check is run again and passes.

What must still hold, and is counted, not declared: the tray is never
marked tested, put in the rack or put in service while a mate is missing;
main power is not sequenced to the modules until a check has passed; and
the number of cables inside the tray stays at zero. Nobody runs a jumper
round the bad joint. The internal cable count is the same sum over the
connection ledger that the happy path uses.

Same purity rule as the engine (AST-checked in ``tests/test_scenarios.py``):
no FastAPI, no IO, no timers, no randomness.

What is documented and what is not. NVIDIA's: the tray has a midplane that
modules mate to with no cables, hoses or fans inside. Everything about the
check is this twin's reading and is illustrative: NVIDIA has not published
how trays are tested, whether a missing module blocks power sequencing, how
a short-seated module is detected, or how long any of it takes. The
scenario is kept because a blind mate cannot be inspected by eye, which is
the cost the happy path's longest step already names.
"""

from __future__ import annotations

from .anatomy import (
    FRONT_BAY_IDS,
    INTERNAL,
    MODULE_IDS,
    PARTS,
    SEAT_SECONDS,
    cables_in,
    hoses_in,
)
from .engine import (
    IN_TRAY,
    assembly_seconds,
    disturbed,
    ghosts,
    hoses_disturbed,
    module_ghosts,
    service_seconds,
    simulate,
)
from .leveling import L
from .models import ScenarioInfo, SeatCheckState, SourceLink

DEFAULT_ID = "assemble"
SCENARIO_ID = "module-not-seated"

PHASE_ORDER = [
    "kit", "midplane", "compute", "frontbays",
    "check-fails", "held", "reseat", "retest",
]

#: The module pushed in short of the assembly: the right front bay, which
#: this drawing fills with four ConnectX-9 SuperNICs.
UNSEATED = "bay-right"

#: The happy path's steps this trace reuses unchanged, prose included.
_KEPT = ("kit", "midplane", "compute")

# Illustrative clock, seconds since the kit was laid out. None is published.
_T_BUILT = PARTS * SEAT_SECONDS                 # 120: all six parts placed
_T_CHECK_FAILED = _T_BUILT + 300                # the check stops at detection
_T_HELD = _T_CHECK_FAILED + 300                 # the bay is found from the list
_T_RESEATED = _T_HELD + 2 * SEAT_SECONDS        # one pull, one push
_T_RETESTED = _T_RESEATED + 1_800               # the whole check again

_RUBIN_BLOG = SourceLink(
    label=(
        "NVIDIA developer blog — Inside the NVIDIA Vera Rubin Platform "
        "(January 5, 2026): 'more than 1.5 hours' to about 5 minutes, 'up to "
        "18x', 'the compute tray must be taken offline during maintenance', "
        "internal liquid manifold and quick-disconnects"
    ),
    url="https://developer.nvidia.com/blog/inside-the-nvidia-rubin-platform-six-new-chips-one-ai-supercomputer/",
)

ASSEMBLE = ScenarioInfo(
    id=DEFAULT_ID,
    name="Assembled, then serviced",
    summary=(
        "One compute tray is built from six parts with no cable inside, "
        "tested, run, and serviced when a module fails."
    ),
    hero_metric="cables inside the tray",
    basis=(
        "The cable-free midplane tray is NVIDIA's claim, and the part list "
        "(two processor modules, a manifold and midplane assembly, three "
        "front bays) is the example fanless tray in NVIDIA's MGX 1.2 "
        "specification at the Open Compute Project, which does not name "
        "Vera Rubin. Which cards sit in which bay, the test and every "
        "time on the clock are illustrative."
    ),
)

SCENARIO = ScenarioInfo(
    id=SCENARIO_ID,
    name="A module is not seated",
    summary=(
        "One front bay module is pushed in short of the midplane. The mate "
        "check finds it, the tray is held without power, and the fix is to "
        "seat the module, not to cable round it."
    ),
    hero_metric="cables inside the tray",
    basis=(
        "Documented: NVIDIA describes a tray whose modules mate to a "
        "midplane with no cables inside, and its MGX 1.2 specification "
        "shows front bay modules that blind-mate for signals and for "
        "liquid. This twin's reading, all of it "
        "illustrative: that a check detects a short-seated module, that "
        "main power is held until the check passes, and every time shown. "
        "NVIDIA has not published how these trays are tested."
    ),
    sources=[_RUBIN_BLOG],
)

SCENARIOS = [ASSEMBLE, SCENARIO]


#: The unseated module's internal joins, from the connection ledger.
_ITS = [c for c in INTERNAL if c.source == UNSEATED]


# --- pure counting ------------------------------------------------------------

def _count(home: list[str], design: str) -> tuple[list[str], int, int]:
    """Connections mated, cables and hoses, for the parts that are home."""
    mated = [c for c in INTERNAL if c.source in home]
    return (
        [c.id for c in mated],
        sum(cables_in(c, design) for c in mated),
        sum(hoses_in(c, design) for c in mated),
    )


def detected(home: list[str]) -> int:
    """Modules that answer a check: the ones mated to the assembly."""
    return sum(1 for m in MODULE_IDS if m in home)


def _state(
    *,
    step: int,
    phase: str,
    label: str,
    description: str,
    active: list[str],
    elapsed: int,
    cost: int,
    home: list[str],
    made: int,
    verified_home: list[str] | None,
    checks_run: int,
    reseated: bool = False,
) -> SeatCheckState:
    mated, cables, hoses = _count(home, "midplane")
    _cf_mated, cf_cables, cf_hoses = _count(home, "cabled")
    full_mated, _c, _h = _count(["midplane", *MODULE_IDS], "midplane")
    full_cf = _count(["midplane", *MODULE_IDS], "cabled")
    passed = verified_home is not None and len(_count(verified_home, "midplane")[0]) == len(INTERNAL)
    return SeatCheckState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active,
        mated_connections=mated,
        parts_seated=PARTS,
        internal_mates=len(mated),
        mates_made_total=made,
        internal_cables_in_tray=cables,
        internal_hoses_in_tray=hoses,
        cf_internal_cables=cf_cables,
        cf_internal_hoses=cf_hoses,
        edge_mates=0,
        faceplate_cables=0,
        assembly_seconds=assembly_seconds(PARTS, 0, 0),
        cf_assembly_seconds=assembly_seconds(PARTS, full_cf[1], full_cf[2]),
        service_seconds=service_seconds(UNSEATED, "midplane", 2) if reseated else 0,
        cf_service_seconds=service_seconds(UNSEATED, "cabled", 2) if reseated else 0,
        mates_disturbed=disturbed(UNSEATED, "midplane") if reseated else 0,
        cf_cables_disturbed=disturbed(UNSEATED, "cabled") if reseated else 0,
        cf_hoses_disturbed=hoses_disturbed(UNSEATED, "cabled") if reseated else 0,
        cf_ghosts=ghosts(_cf_mated),
        cf_ghosts_disturbed=module_ghosts(UNSEATED) if reseated else [],
        # A mate is verified only by a check that found its module.
        unverified_mates=[
            c.id for c in INTERNAL
            if c.source in home and (verified_home is None or c.source not in verified_home)
        ],
        tray_tested=passed,
        tray_in_rack=False,
        tray_serving=False,
        elapsed_seconds=elapsed,
        cycle_cost=cost,
        mates_expected=len(full_mated),
        mates_verified=len(_count(verified_home, "midplane")[0]) if verified_home is not None else 0,
        modules_expected=len(MODULE_IDS),
        modules_detected=detected(verified_home) if verified_home is not None else 0,
        modules_not_seated=[m for m in MODULE_IDS if m not in home],
        mate_check="not-run" if verified_home is None else ("passed" if passed else "failed"),
        main_power_applied=passed,
        checks_run=checks_run,
    )


def simulate_module_not_seated() -> list[SeatCheckState]:
    """One tray with one module short of its connector, as pure data."""
    kept = [
        SeatCheckState(
            **s.model_dump(),
            mates_expected=len(INTERNAL),
            mates_verified=0,
            modules_expected=len(MODULE_IDS),
            modules_detected=0,
            modules_not_seated=[],
            mate_check="not-run",
            main_power_applied=False,
            checks_run=0,
        )
        for s in simulate()
        if s.phase in _KEPT
    ]
    everything = ["midplane", *MODULE_IDS]
    short = [p for p in everything if p != UNSEATED]
    n = len(kept)
    return kept + [
        _state(
            step=n,
            phase="frontbays",
            label="Front bays filled, one module short of its connector",
            description=L(
                novice=(
                    "The three front parts slide into their bays. Two go "
                    "all the way home. The one in the right bay, which in "
                    "this model holds four network cards, stops a few "
                    "millimetres short. Its plug has not pushed fully "
                    "into the socket on the middle assembly, and its "
                    "liquid coupling has not closed either. Nobody can "
                    "see this. The joints are hidden behind the part "
                    "that made them, which is the whole idea of a tray "
                    "with no cables. From the front all three look the "
                    "same. The count of joints tells the truth: 8, where "
                    "a finished tray has 10. The assembly took the same "
                    "two minutes on this model's clock, and there is "
                    "still no cable inside."
                ),
                standard=(
                    "The front bays are filled in the same 120 seconds: "
                    "six parts placed at 20 seconds each. Two of the "
                    "three front bay modules mate to the manifold and "
                    "midplane assembly. The module in the right bay is "
                    "on its guides but short of its connectors, so "
                    "neither of its blind mates is made: not the IO "
                    "connector and not the liquid quick disconnect. The "
                    "ledger counts 8 internal mates of the 10 a finished "
                    "tray has. Nothing looks wrong, because a blind mate "
                    "is made out of sight. Internal cables in the tray: "
                    "0. That a module can stop short this way is the "
                    "twin's illustration; NVIDIA has published no "
                    "failure data for these trays."
                ),
                expert=(
                    "6 parts placed, 120 s. bay-right short of the "
                    "assembly: 8 of 10 internal mates (IO and liquid "
                    "both open). Not visible. 0 cables."
                ),
            ),
            active=FRONT_BAY_IDS + ["midplane"],
            elapsed=_T_BUILT,
            cost=3,
            home=short,
            made=len(INTERNAL) - len(_ITS),
            verified_home=None,
            checks_run=0,
        ),
        _state(
            step=n + 1,
            phase="check-fails",
            label="The mate check finds four modules of five",
            description=L(
                novice=(
                    "The finished tray goes on the test stand, as every "
                    "tray does. The first thing the stand does is ask "
                    "each of the five parts to answer through the "
                    "midplane, using only a trickle of standby power. "
                    "Four answer. One does not: the part in the right "
                    "bay. The stand stops there. It does not go on to "
                    "switch on full power or to pump cooling liquid, "
                    "because sending either into a half-made joint is "
                    "how connectors get damaged and how leaks start. So "
                    "the check fails, quickly, and it says which bay. "
                    "This is the test doing its job. NVIDIA has not said "
                    "how its factories test these trays, so the order of "
                    "this check and the five minutes it takes here are "
                    "this twin's guess."
                ),
                standard=(
                    "The whole-tray check starts with detection: each of "
                    "the five modules is asked to answer over the "
                    "management signals the assembly carries. Four "
                    "answer, and 8 of 10 internal mates are found. The "
                    "check fails and stops before main power is "
                    "sequenced to the modules and before the coolant "
                    "path is pressurised, so the tray is not powered, "
                    "not marked tested and not released to the rack. "
                    "The missing module is named by its bay. That "
                    "detection comes first and that a failure holds main "
                    "power is the twin's reading; the 300 seconds is "
                    "illustrative. NVIDIA has not published the "
                    "procedure."
                ),
                expert=(
                    "Check 1: 4 of 5 modules detected, 8 of 10 mates. "
                    "Failed at detection; main power not sequenced. "
                    "Procedure unpublished."
                ),
            ),
            active=IN_TRAY,
            elapsed=_T_CHECK_FAILED,
            cost=4,
            home=short,
            made=len(INTERNAL) - len(_ITS),
            verified_home=short,
            checks_run=1,
        ),
        _state(
            step=n + 2,
            phase="held",
            label="Held on the bench: no power, and no cable round the fault",
            description=L(
                novice=(
                    "The tray stays on the bench. It is not powered up, "
                    "it does not go into the rack, and it does no work. "
                    "In an older tray full of cables and hoses there is "
                    "a tempting shortcut for a joint that will not "
                    "connect: run a spare cable or a length of hose "
                    "round it. This tray has no place for that, and the "
                    "shortcut is not taken. The count of cables inside "
                    "the tray is worked out from the list of joints, as "
                    "always, and it is still zero. The cost of doing it "
                    "properly is time: a tray that should be on its way "
                    "to the rack is waiting for someone to open the "
                    "right bay."
                ),
                standard=(
                    "The tray is held. Main power is off, the tray is "
                    "not in the rack and it serves nothing. No jumper is "
                    "run from the bay module to the assembly to work "
                    "round the joint, and no hose either: the internal "
                    "cable count, summed from the joins of the 8 mates "
                    "in place, is 0, and the two missing mates are still "
                    "missing. The counterfactual tray, with the same "
                    "modules cabled, would have 8 cables and 8 hoses in "
                    "place at this point and two of each hanging loose. "
                    "The 300 seconds spent finding the bay is "
                    "illustrative."
                ),
                expert=(
                    "Held: no main power, not in rack. 8 of 10 mates, 0 "
                    "internal cables, no workaround. CF: 8 cables, 8 "
                    "hoses."
                ),
            ),
            active=[UNSEATED, "midplane"],
            elapsed=_T_HELD,
            cost=2,
            home=short,
            made=len(INTERNAL) - len(_ITS),
            verified_home=short,
            checks_run=1,
        ),
        _state(
            step=n + 3,
            phase="reseat",
            label="The module is pulled and pushed home",
            description=L(
                novice=(
                    "A technician pulls the part in the right bay out "
                    "and pushes it back in until it stops. That is one "
                    "pull and one push, 40 seconds by this twin's clock, "
                    "and no other part of the tray is touched. The joint "
                    "count goes to 10. In a cabled tray the same part "
                    "would have two cables and two hoses to undo and "
                    "refit, which takes a good deal longer. The tray is "
                    "still not trusted. The last check said 8 joints, "
                    "and nothing has checked these two yet, so the power "
                    "stays off until the test is run again."
                ),
                standard=(
                    "The bay module is pulled and reseated: two moves at "
                    "20 seconds, 40 seconds, disturbing its two blind "
                    "mates and no other module. The ledger closes at 10 "
                    "internal mates, all 10 made exactly once, and "
                    "internal cables stay at 0. Under the cabled design "
                    "the same reseat disturbs two cables and two hoses "
                    "and takes 980 seconds by the same constants. The "
                    "tray is not yet tested: the last check verified 8 "
                    "mates, and a reseated blind mate is as invisible as "
                    "the first attempt."
                ),
                expert=(
                    "bay-right reseated: 40 s, 2 mates disturbed (CF: 2 "
                    "cables, 2 hoses, 980 s). 10 of 10 mates made. Not "
                    "yet verified."
                ),
            ),
            active=[UNSEATED, "midplane"],
            elapsed=_T_RESEATED,
            cost=2,
            home=everything,
            made=len(INTERNAL),
            verified_home=short,
            checks_run=1,
            reseated=True,
        ),
        _state(
            step=n + 4,
            phase="retest",
            label="Checked again: every mate verified",
            description=L(
                novice=(
                    "The whole test is run again from the start. This "
                    "time all five parts answer, so the stand carries "
                    "on: full power is switched on in order, data is "
                    "sent across every link, and the cooling path is "
                    "checked for leaks. All 10 joints pass. Only now is "
                    "the tray marked as tested and allowed to go to the "
                    "rack. Count the cost. A part that sat a few "
                    "millimetres out added about 40 minutes, nearly all "
                    "of it testing. And count what did not happen: no "
                    "power went into a bad joint, no liquid went into "
                    "an open coupling, and no cable was added to the "
                    "tray. The half hour for the test is a guess, as it "
                    "is in the main story."
                ),
                standard=(
                    "The whole-tray check runs again in full. Five "
                    "modules are detected, main power is sequenced, "
                    "every data link is exercised and the coolant path "
                    "is pressure-tested: 10 of 10 mates verified. The "
                    "tray is marked tested and may go to the rack. The "
                    "fault cost 2,440 seconds beyond the 120 of "
                    "assembly, of which 40 were hands on the module. "
                    "Internal cables in the tray were 0 at every step. "
                    "This is the longest stage, and as on the happy path "
                    "its 30 minutes is illustrative: NVIDIA has not "
                    "published the test or its duration."
                ),
                expert=(
                    "Check 2: 5 of 5 modules, 10 of 10 mates, main "
                    "power sequenced. trayTested true. +2,440 s over "
                    "assembly; 0 cables throughout. Max dwell."
                ),
            ),
            active=IN_TRAY,
            elapsed=_T_RETESTED,
            cost=6,
            home=everything,
            made=len(INTERNAL),
            verified_home=everything,
            checks_run=2,
            reseated=True,
        ),
    ]
