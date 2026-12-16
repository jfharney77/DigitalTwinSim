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

A second scenario, ``midplane-fault`` (TI-082), is the dear repair: the
manifold and midplane assembly itself fails, so all five modules come out and
go back. See the section of that name below.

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
    RACK_MATES,
    SEAT_SECONDS,
    SUPERCHIP_IDS,
    cables_in,
    hoses_in,
)
from .engine import (
    IN_TRAY,
    SERVICED,
    _T_FAULT,
    assembly_seconds,
    disturbed,
    ghosts,
    hoses_disturbed,
    module_ghosts,
    service_seconds,
    simulate,
    tray_ledger,
)
from .leveling import L
from .models import (
    AssembleState,
    Design,
    FaultRow,
    ScenarioInfo,
    SeatCheckState,
    SourceLink,
)
from .wear import with_wear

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

MIDPLANE_ID = "midplane-fault"

_SERVICE_MANUAL = SourceLink(
    label=(
        "NVIDIA DGX VR NVL72 Service Manual (October 7, 2026): the "
        "customer-replaceable units are the E1.S cache drive, two tray "
        "batteries, the power supply and the power shelf management module; "
        "'An authorized NVIDIA representative must replace components that "
        "aren't on this list.' No midplane or manifold procedure is in it"
    ),
    url="https://docs.nvidia.com/dgx/dgxvr-service-manual/dgxvr-service-manual.pdf",
)

_MGX_SPEC = SourceLink(
    label=(
        "Open Compute Project: MGX Accelerated Computing Rack and Trays "
        "Design Specification 1.2.0, section 5.5: 'a manifold and midplane "
        "assembly' that hosts the blind mate liquid and IO connectors. It "
        "does not say how the assembly is replaced"
    ),
    url="https://www.opencompute.org/wp-content/uploads/2026/10/MGX-Accelerated-Computing-Rack-and-Trays-Specification-1.2.0-Final.pdf",
)

MIDPLANE_SCENARIO = ScenarioInfo(
    id=MIDPLANE_ID,
    name="The midplane assembly fails",
    summary=(
        "The fault is in the manifold and midplane assembly itself. All five "
        "modules come out and go back, all ten internal mates are remade and "
        "the whole tray is tested again."
    ),
    hero_metric="joins disturbed by the repair",
    basis=(
        "Documented: NVIDIA's MGX 1.2 specification lists one manifold and "
        "midplane assembly that every module blind-mates to, and NVIDIA says "
        "the tray must be offline for maintenance. Assumed by this twin: that "
        "the assembly is one field-replaceable unit, that replacing it means "
        "taking all five modules out, and every time shown. NVIDIA has "
        "published no service procedure, time or failure rate for it."
    ),
    sources=[_MGX_SPEC, _RUBIN_BLOG, _SERVICE_MANUAL],
)

SCENARIOS = [ASSEMBLE, SCENARIO, MIDPLANE_SCENARIO]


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
    return with_wear(kept + [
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
    ])


# === midplane-fault (TI-082) ===================================================
#
# The dear repair. The bay swap on the happy path disturbs two joins; a fault
# in the manifold and midplane assembly disturbs all ten, because every module
# mates to it. Nothing below is new data: the counts are the connection
# ledger's and the seconds are the twin's three constants. That the assembly is
# one field-replaceable unit is an assumption (MGX 1.2 lists "a manifold and
# midplane assembly" and says nothing about replacing it). The joins between
# the assembly and the chassis are not in the ledger and are not counted.

MIDPLANE_PHASE_ORDER = [
    "drain", "remove", "strip", "swap-assembly", "repopulate", "retest", "return",
]

#: Cables the same electrical fault costs in the cabled tray (an assumption).
CABLED_FAULT_CABLES = 1


def assembly_service_seconds(design: Design) -> int:
    """Hands-on time to repair the fault that costs the midplane design its
    assembly. Midplane: every part out and every part back, twelve moves of
    one seat each. Cabled: the same electrical fault is assumed to be one
    cable, removed and refitted, with no module or hose touched."""
    if design == "midplane":
        return 2 * assembly_seconds(PARTS, 0, 0)
    return 2 * assembly_seconds(0, CABLED_FAULT_CABLES, 0)


def _liquid_joins(modules: list[str]) -> int:
    return sum(1 for c in INTERNAL if c.source in modules and c.carrier == "fluid")


def comparison() -> list[FaultRow]:
    """The two faults side by side for both designs."""
    bay = SERVICED
    bay_cables, bay_hoses = disturbed(bay, "cabled"), hoses_disturbed(bay, "cabled")
    bay_mates = disturbed(bay, "midplane")
    every_mate = sum(disturbed(m, "midplane") for m in MODULE_IDS)
    rows = [
        ("bay-module", "midplane", service_seconds(bay, "midplane", 2),
         bay_mates, f"{bay_mates} blind mates", _liquid_joins([bay]),
         "one front bay module"),
        ("bay-module", "cabled", service_seconds(bay, "cabled", 2),
         bay_cables + bay_hoses, f"{bay_cables} cables, {bay_hoses} hoses",
         _liquid_joins([bay]), "one front bay module"),
        ("assembly", "midplane", assembly_service_seconds("midplane"),
         every_mate, f"{every_mate} blind mates", _liquid_joins(list(MODULE_IDS)),
         "manifold and midplane assembly"),
        ("assembly", "cabled", assembly_service_seconds("cabled"),
         CABLED_FAULT_CABLES, f"{CABLED_FAULT_CABLES} cable", 0, "one cable"),
    ]
    faults = {
        "bay-module": "A front bay module fails",
        "assembly": "A signal path between modules fails",
    }
    designs = {"midplane": "midplane tray", "cabled": "cabled tray"}
    return [
        FaultRow(
            fault=fault, design=design, fault_label=faults[fault],
            design_label=designs[design], hands_on_seconds=seconds,
            joins_disturbed=joins, joins_text=text,
            liquid_joins_opened=liquid, spare=spare,
        )
        for fault, design, seconds, joins, text, liquid, spare in rows
    ]


def comparison_note() -> str:
    mid, cab = assembly_service_seconds("midplane"), assembly_service_seconds("cabled")
    every = len(INTERNAL)
    return L(
        novice=(
            f"Read the two bottom rows together, because the answer is mixed. "
            f"Swapping the middle part takes {mid} seconds of hands-on work, "
            f"and fixing one cable in the older kind of tray takes {cab}. The "
            f"times are close. What differs is what gets touched: {every} "
            f"joints, five of them carrying liquid, against one cable. The "
            f"older tray here is imagined, and so is the idea that the fault "
            f"would be a single cable. A cable buried under other parts could "
            f"take longer, and this model does not count that."
        ),
        standard=(
            f"The result is mixed. Hands-on time for the assembly swap "
            f"({mid} s, twelve moves) is close to one cable's removal and refit "
            f"({cab} s), but the swap disturbs {every} joins against one, opens "
            f"five liquid joins against none and needs a larger spare. The "
            f"cabled rows assume the same electrical fault is a single cable "
            f"that can be reached without moving a module. All seconds are the "
            f"twin's, and test and drain time are not in them."
        ),
        expert=(
            f"Mixed: {mid} s vs {cab} s hands-on; {every} joins vs 1, 5 liquid "
            f"vs 0. Cabled case assumes one accessible cable. Twin constants."
        ),
    )


def _fault_state(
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
    verified: bool,
    in_rack: bool,
    serving: bool,
    moves: int,
) -> AssembleState:
    """One step. ``home`` is what is seated; a module counts as mated only
    while the assembly it mates to is seated too. ``moves`` is the hands-on
    moves made so far, one seat each."""
    there = home if "midplane" in home else []
    mated, cables, hoses = _count(there, "midplane")
    cf_mated, cf_cables, cf_hoses = _count(there, "cabled")
    full = tray_ledger("run")
    edge = [c.id for c in RACK_MATES] if in_rack else []
    # The network cables: everything mated in service that is neither an
    # internal mate nor a rack mate.
    others = {c.id for c in INTERNAL} | {c.id for c in RACK_MATES}
    faceplate = [i for i in full.mated if i not in others] if in_rack else []
    touched = moves > 0
    built_cables = tray_ledger("frontbays", "cabled")
    return AssembleState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active,
        mated_connections=mated + edge + faceplate,
        parts_seated=len(home),
        internal_mates=len(mated),
        mates_made_total=made,
        internal_cables_in_tray=cables,
        internal_hoses_in_tray=hoses,
        cf_internal_cables=cf_cables,
        cf_internal_hoses=cf_hoses,
        edge_mates=len(edge),
        faceplate_cables=len(faceplate),
        assembly_seconds=assembly_seconds(PARTS, 0, 0),
        cf_assembly_seconds=assembly_seconds(PARTS, built_cables.cables, built_cables.hoses),
        service_seconds=moves * assembly_seconds(1, 0, 0),
        # The cabled tray's one cable: out while ours is stripped, back when
        # ours is repopulated.
        cf_service_seconds=(
            0 if not touched
            else assembly_service_seconds("cabled") // (2 if moves < 2 * PARTS else 1)
        ),
        mates_disturbed=(
            sum(disturbed(m, "midplane") for m in MODULE_IDS) if touched else 0
        ),
        cf_cables_disturbed=CABLED_FAULT_CABLES if touched else 0,
        cf_hoses_disturbed=0,
        cf_ghosts=ghosts(cf_mated),
        cf_ghosts_disturbed=[],
        unverified_mates=[] if verified else mated,
        tray_tested=verified,
        tray_in_rack=in_rack,
        tray_serving=serving,
        elapsed_seconds=elapsed,
        cycle_cost=cost,
    )


def simulate_midplane_fault() -> list[AssembleState]:
    """One tray whose manifold and midplane assembly is replaced, as pure data."""
    everything = ["midplane", *MODULE_IDS]
    every = len(INTERNAL)
    seat = SEAT_SECONDS
    # Illustrative clock, continuing the happy path's: the same day of service
    # on which its bay module fails. None of it is published.
    t_drain = _T_FAULT + 600
    t_remove = t_drain + 900
    t_strip = t_remove + len(MODULE_IDS) * seat
    t_swap = t_strip + seat
    t_repop = t_swap + PARTS * seat
    t_retest = t_repop + 1_800
    t_return = t_retest + 900
    return with_wear([
        _fault_state(
            step=0,
            phase="drain",
            label="Fault in the assembly: the tray is drained",
            description=L(
                novice=(
                    "This time the broken part is not one of the five "
                    "modules. It is the middle part they all plug into, the "
                    "manifold and midplane assembly, which carries the signals "
                    "and the cooling liquid between them. Work is moved off "
                    "the tray first. This model assumes the middle part is "
                    "replaced as one piece. NVIDIA lists it as one assembly "
                    "but has not said how, or whether, it is replaced on its "
                    "own, and its service manual for its own complete system "
                    "does not list it among the parts a customer changes. If "
                    "it is really two parts that can be changed separately, "
                    "this story makes the repair look more costly than it is."
                ),
                standard=(
                    "A signal path through the manifold and midplane assembly "
                    "has failed, and work is drained from the tray. The twin "
                    "assumes the assembly is one field-replaceable unit. MGX "
                    "1.2 section 5.5 lists 'a manifold and midplane assembly' "
                    "and gives no service procedure, and NVIDIA's DGX VR NVL72 "
                    "Service Manual does not list it as customer-replaceable. "
                    "If the manifold and the midplane can be replaced "
                    "separately, this scenario overstates the cost. The fault "
                    "itself is illustrative: no failure rate is published."
                ),
                expert=(
                    "Assembly fault, tray drained. Single-FRU assumption; "
                    "unconfirmed (MGX 1.2 5.5, no procedure; not a listed CRU "
                    "in the DGX VR manual)."
                ),
            ),
            active=["midplane"],
            elapsed=t_drain,
            cost=2,
            home=everything,
            made=every,
            verified=True,
            in_rack=True,
            serving=False,
            moves=0,
        ),
        _fault_state(
            step=1,
            phase="remove",
            label="Tray out of the rack",
            description=L(
                novice=(
                    "The network cables are unplugged from the front and the "
                    "tray slides out of the rack. Its joints to the rack, for "
                    "power, data and cooling liquid, part as it moves. Inside, "
                    "everything is still joined: ten internal joints and no "
                    "cables. NVIDIA says this kind of tray has to be taken out "
                    "of service to be worked on."
                ),
                standard=(
                    "The faceplate cables come off and the tray is withdrawn, "
                    "parting the four rack mates. All 10 internal mates are "
                    "still made and internal cables are 0. NVIDIA says the "
                    "compute tray must be taken offline during maintenance."
                ),
                expert=(
                    "Faceplate unplugged, 4 rack mates parted. Internal 10, "
                    "cables 0."
                ),
            ),
            active=["rack-busbar", "rack-spine", "rack-coolant"],
            elapsed=t_remove,
            cost=1,
            home=everything,
            made=every,
            verified=True,
            in_rack=False,
            serving=False,
            moves=0,
        ),
        _fault_state(
            step=2,
            phase="strip",
            label="Stripped: all five modules out",
            description=L(
                novice=(
                    "To get the middle part out, everything plugged into it "
                    "has to be pulled first. Both processor boards and all "
                    "three front parts come out: five pulls of twenty seconds "
                    "each on this model's clock. Every one of the ten joints "
                    "is now open, including the five that carry liquid. There "
                    "are still no cables and no hoses to undo. In an older "
                    "tray with cables, the same broken signal might have been "
                    "one cable, and no part would have moved."
                ),
                standard=(
                    "Every module blind-mates to the assembly, so all five "
                    "come out before it can: 5 moves at 20 s, 100 s. All 10 "
                    "internal mates are open, 5 of them liquid joins. There "
                    "is no hose to undo, because each liquid join is a quick "
                    "disconnect that parts with its module. In the cabled "
                    "tray the same electrical fault is assumed to be one "
                    "cable."
                ),
                expert=(
                    "5 modules out, 100 s. 10 mates open (5 liquid). Cabled "
                    "equivalent: 1 cable."
                ),
            ),
            active=SUPERCHIP_IDS + FRONT_BAY_IDS,
            elapsed=t_strip,
            cost=3,
            home=["midplane"],
            made=every,
            verified=False,
            in_rack=False,
            serving=False,
            moves=len(MODULE_IDS),
        ),
        _fault_state(
            step=3,
            phase="swap-assembly",
            label="The faulty assembly comes out",
            description=L(
                novice=(
                    "Now the faulty middle part is lifted out, and for a "
                    "moment the tray holds none of its six parts. The "
                    "replacement is a whole assembly, with its circuit board "
                    "and its pipework together. Keeping one on the shelf is a "
                    "bigger thing than keeping a spare cable. How the part is "
                    "fastened into the tray is not something NVIDIA has "
                    "described, so this model counts it as one move."
                ),
                standard=(
                    "The faulty assembly is lifted out and the chassis holds "
                    "0 of its 6 parts. The spare is the whole manifold and "
                    "midplane assembly. One move at 20 s; how the assembly is "
                    "fastened and joined to the chassis pipework is "
                    "unpublished, and those joins are not in the ledger."
                ),
                expert=(
                    "Old assembly out, 0 of 6 seated. Spare: whole assembly. "
                    "Chassis joins uncounted."
                ),
            ),
            active=["midplane"],
            elapsed=t_swap,
            cost=2,
            home=[],
            made=every,
            verified=False,
            in_rack=False,
            serving=False,
            moves=len(MODULE_IDS) + 1,
        ),
        _fault_state(
            step=4,
            phase="repopulate",
            label="Spare seated, five modules back",
            description=L(
                novice=(
                    "The new middle part goes in, then the five parts go back "
                    "one at a time. That is six more moves, twelve in all, or "
                    "four minutes of hands-on work. Ten joints are made again, "
                    "every one hidden behind the part that made it. None of "
                    "them has been checked yet, so the tray is not trusted and "
                    "stays on the bench."
                ),
                standard=(
                    "The spare assembly is seated and the five modules follow: "
                    "6 moves, 12 in all, 240 s of hands-on time. All 10 "
                    "internal mates are remade, taking the count of mates made "
                    "from 10 to 20, and all 10 are unverified. Internal cables "
                    "and hoses remain 0."
                ),
                expert=(
                    "Spare plus 5 modules in: 240 s total. 10 remade, made "
                    "total 20, 10 unverified."
                ),
            ),
            active=["midplane", *MODULE_IDS],
            elapsed=t_repop,
            cost=3,
            home=everything,
            made=2 * every,
            verified=False,
            in_rack=False,
            serving=False,
            moves=2 * PARTS,
        ),
        _fault_state(
            step=5,
            phase="retest",
            label="The whole tray is tested again",
            description=L(
                novice=(
                    "Because every joint was opened, the whole tray is tested "
                    "from the start: power switched on in order, data sent "
                    "across every link and the liquid path checked for leaks. "
                    "All ten joints pass. The half hour shown is this model's "
                    "guess, the same one it uses when the tray is first built."
                ),
                standard=(
                    "The whole-tray check runs in full: all 10 remade mates "
                    "are verified and the coolant path is pressure-tested. "
                    "Unverified mates fall from 10 to 0. As on the happy path "
                    "the 30 minutes is illustrative; NVIDIA has not published "
                    "the test."
                ),
                expert=(
                    "Full retest: 10 of 10 verified, unverified 0. 1,800 s, "
                    "illustrative."
                ),
            ),
            active=IN_TRAY,
            elapsed=t_retest,
            cost=6,
            home=everything,
            made=2 * every,
            verified=True,
            in_rack=False,
            serving=False,
            moves=2 * PARTS,
        ),
        _fault_state(
            step=6,
            phase="return",
            label="Back in the rack and serving",
            description=L(
                novice=(
                    "The tray slides back into the rack, the network cables "
                    "go back into its front and it takes work again. The "
                    "repair needed four minutes of hands, a whole spare "
                    "assembly, and every one of the ten joints opened and "
                    "closed. A broken bay part earlier in this model needed "
                    "forty seconds and two joints."
                ),
                standard=(
                    "The tray is reinserted, its faceplate cables are "
                    "replugged and it serves. The repair cost 240 s of "
                    "hands-on time, 10 joins disturbed and a whole assembly "
                    "as the spare, against 40 s, 2 joins and one module for "
                    "the bay swap. No mate is in service unverified."
                ),
                expert=(
                    "Returned to service. 240 s, 10 joins, assembly spare; "
                    "bay swap 40 s, 2 joins."
                ),
            ),
            active=["rack-busbar", "rack-spine", "rack-coolant", "midplane"],
            elapsed=t_return,
            cost=2,
            home=everything,
            made=2 * every,
            verified=True,
            in_rack=True,
            serving=True,
            moves=2 * PARTS,
        ),
    ])
