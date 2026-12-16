"""Pure assembly-and-service engine for the Vera Rubin NVL72 compute tray.

``simulate()`` returns the deterministic trace of one compute tray being
assembled, tested, inserted in the rack, run, and then serviced when one
front-bay module fails. Same purity rule as every other twin in this repo:
no FastAPI, no IO, no timers, no randomness. The frontend owns the playback
clock, and each ``AssembleState`` is plain data the renderer consumes.
``cycle_cost`` marks the long stage (verifying every mate) so the UI dwells
on it.

The one idea is that the tray has no cables inside, and the engine does not
assert it, it counts it. ``SEATS`` says which parts are seated in which
phase, ``tray_ledger()`` walks that schedule over the anatomy's connection
ledger, and the number of internal cables is whatever the joins of the
mated connections add up to under a design. Under the ``"midplane"`` design
the sum is zero. Under the ``"cabled"`` design, the same function over the
same ledger gives the counterfactual (tests check both).

The part list is the example fanless compute tray of NVIDIA's MGX 1.2
specification at the Open Compute Project (see ``anatomy.py``): one manifold
and midplane assembly, two processor modules, three front bay modules.

Times are a three-constant model (seconds per seated part, per cable, per
hose). The constants are illustrative. They were fitted in the first build
to a fifteen-part list the specification contradicts, and were deliberately
not refitted when the list was rebuilt (DCI-020, 5 December 2026), so the
totals here are the model's and not NVIDIA's. Everything else on the clock
is illustrative too; NVIDIA has not published the tray's test procedure or
any per-module service time. NVIDIA does say the compute tray must be taken offline for
maintenance, which is why the trace drains the tray before the swap.
"""

from __future__ import annotations

from typing import NamedTuple

from .anatomy import (
    CABLE_SECONDS,
    CONNECTIONS,
    FACEPLATE,
    FRONT_BAY_IDS,
    HOSE_SECONDS,
    INTERNAL,
    MODULE_IDS,
    PARTS,
    RACK_MATES,
    REGIONS,
    SEAT_SECONDS,
    SUPERCHIP_IDS,
    cables_in,
    connections_of,
    hoses_in,
)
from .leveling import L
from .models import Arithmetic, AssembleState, Ghost
from .wear import with_wear

PHASES = [
    "kit", "midplane", "compute", "frontbays", "test",
    "insert", "fabric", "run", "fault", "service", "returned",
]

#: phase -> the parts seated in it. Every part appears once.
SEATS: dict[str, list[str]] = {
    "midplane": ["midplane"],
    "compute": list(SUPERCHIP_IDS),
    "frontbays": list(FRONT_BAY_IDS),
}

#: The module the service half of the trace replaces: the left front bay,
#: which this drawing fills with four ConnectX-9 SuperNICs.
SERVICED = "bay-left"

#: The last phase of hands-on assembly.
LAST_ASSEMBLY_PHASE = "frontbays"


class Ledger(NamedTuple):
    """What ``tray_ledger`` counts at one phase, under one design."""

    mated: list[str]        # ids of every connection mated right now
    parts: int              # parts seated right now
    internal_mates: int     # internal joins in place right now
    mates_made_total: int   # internal mating actions so far, remakes included
    cables: int             # cables inside the tray, under the design
    hoses: int              # hoses inside the tray, under the design
    edge_mates: int         # tray-to-rack blind mates in place
    faceplate_cables: int   # scale-out network cables plugged in
    unverified: list[str]   # internal mates made since the last tray test


def tray_ledger(
    upto: str,
    design: str = "midplane",
    seats: dict[str, list[str]] = SEATS,
    serviced: str = SERVICED,
) -> Ledger:
    """Walk the seating schedule through phase ``upto`` and count.

    The hero figure is ``cables``: it is the sum, over the internal
    connections mated right now, of the cables each join needs under
    ``design``. Nothing here knows the answer in advance."""
    seated: list[str] = []
    mated = []
    unverified: list[str] = []
    made = 0
    for phase in PHASES:
        for part in seats.get(phase, []):
            seated.append(part)
            for c in INTERNAL:
                if c.source == part:
                    mated.append(c)
                    unverified.append(c.id)
                    made += 1
        if phase == "test":
            # The whole-tray test is the only thing that verifies a mate.
            unverified = []
        if phase == "insert":
            mated.extend(RACK_MATES)
        if phase == "fabric":
            mated.extend(FACEPLATE)
        if phase == "service":
            # The failed module is out: its mate and its faceplate cable go.
            seated.remove(serviced)
            mated = [c for c in mated if c.source != serviced]
            unverified = [i for i in unverified if i in {c.id for c in mated}]
        if phase == "returned":
            seated.append(serviced)
            for c in connections_of(serviced):
                mated.append(c)
                if c.scope == "internal":
                    unverified.append(c.id)
                    made += 1
        if phase == upto:
            break
    internal = [c for c in mated if c.scope == "internal"]
    return Ledger(
        mated=[c.id for c in mated],
        parts=len(seated),
        internal_mates=len(internal),
        mates_made_total=made,
        cables=sum(cables_in(c, design) for c in internal),
        hoses=sum(hoses_in(c, design) for c in internal),
        edge_mates=sum(1 for c in mated if c.scope == "edge" and c.join == "blindmate"),
        faceplate_cables=sum(1 for c in mated if c.scope == "edge" and c.join == "cable"),
        unverified=unverified,
    )


_INTERNAL_BY_ID = {c.id: c for c in INTERNAL}


def ghosts(connection_ids: list[str], design: str = "cabled") -> list[Ghost]:
    """The cables and hoses ``design`` needs for these connections, one
    entry per internal connection with a nonzero count. It calls the same
    ``cables_in`` and ``hoses_in`` that ``tray_ledger`` sums, so the counts
    add up to the ledger's on any list of mated ids. Edge connections are
    skipped: the faceplate cables are real and are drawn as such."""
    out: list[Ghost] = []
    for cid in connection_ids:
        c = _INTERNAL_BY_ID.get(cid)
        if c is None:
            continue
        cables, hoses = cables_in(c, design), hoses_in(c, design)
        if cables:
            out.append(Ghost(connection=c.id, kind="cable", count=cables))
        if hoses:
            out.append(Ghost(connection=c.id, kind="hose", count=hoses))
    return out


def module_ghosts(module: str, design: str = "cabled") -> list[Ghost]:
    """The cables and hoses a swap of ``module`` undoes under ``design``."""
    return ghosts([c.id for c in INTERNAL if c.source == module], design)


def assembly_seconds(parts: int, cables: int, hoses: int) -> int:
    """Hands-on assembly time: every part is seated, and every cable and
    hose is fitted. With no cables and no hoses only the seats remain."""
    return parts * SEAT_SECONDS + cables * CABLE_SECONDS + hoses * HOSE_SECONDS


def service_seconds(module: str, design: str, moves: int) -> int:
    """Hands-on time to pull (``moves`` = 1) or pull and replace (2) one
    module: one seat per move, plus undoing or redoing each of its internal
    cables and hoses under ``design``."""
    mine = [c for c in INTERNAL if c.source == module]
    cables = sum(cables_in(c, design) for c in mine)
    hoses = sum(hoses_in(c, design) for c in mine)
    return moves * assembly_seconds(1, cables, hoses)


def disturbed(module: str, design: str) -> int:
    """Internal joins a swap of ``module`` touches: blind mates under the
    midplane design, cables under the cabled one."""
    mine = [c for c in INTERNAL if c.source == module]
    if design == "midplane":
        return len(mine)
    return sum(cables_in(c, design) for c in mine)


def hoses_disturbed(module: str, design: str) -> int:
    """Hoses a swap of ``module`` undoes under ``design`` (none under the
    midplane design, where the liquid join is a blind mate)."""
    return sum(hoses_in(c, design) for c in INTERNAL if c.source == module)


def arithmetic() -> Arithmetic:
    full = tray_ledger(LAST_ASSEMBLY_PHASE, "midplane")
    cf = tray_ledger(LAST_ASSEMBLY_PHASE, "cabled")
    return Arithmetic(
        seat_seconds=SEAT_SECONDS,
        cable_seconds=CABLE_SECONDS,
        hose_seconds=HOSE_SECONDS,
        parts=PARTS,
        internal_mates=full.internal_mates,
        cf_cables=cf.cables,
        cf_hoses=cf.hoses,
        assembly_seconds=assembly_seconds(full.parts, full.cables, full.hoses),
        cf_assembly_seconds=assembly_seconds(cf.parts, cf.cables, cf.hoses),
    )


IN_TRAY = [r.id for r in REGIONS if r.in_tray]
RACK_SIDE = ["rack-busbar", "rack-spine", "rack-coolant"]
EVERYTHING = [r.id for r in REGIONS]
_SERVICE_MOVES = {"service": 1, "returned": 2}


def _state(
    *,
    step: int,
    phase: str,
    label: str,
    description: str,
    active: list[str],
    elapsed: int,
    cost: int = 1,
) -> AssembleState:
    i = PHASES.index(phase)
    now = tray_ledger(phase, "midplane")
    cf = tray_ledger(phase, "cabled")
    # Assembly time stops accruing once the last module is seated.
    built_phase = phase if i <= PHASES.index(LAST_ASSEMBLY_PHASE) else LAST_ASSEMBLY_PHASE
    built, cf_built = tray_ledger(built_phase, "midplane"), tray_ledger(built_phase, "cabled")
    moves = _SERVICE_MOVES.get(phase, 0)
    return AssembleState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active,
        mated_connections=now.mated,
        parts_seated=now.parts,
        internal_mates=now.internal_mates,
        mates_made_total=now.mates_made_total,
        internal_cables_in_tray=now.cables,
        internal_hoses_in_tray=now.hoses,
        cf_internal_cables=cf.cables,
        cf_internal_hoses=cf.hoses,
        edge_mates=now.edge_mates,
        faceplate_cables=now.faceplate_cables,
        assembly_seconds=assembly_seconds(built.parts, built.cables, built.hoses),
        cf_assembly_seconds=assembly_seconds(cf_built.parts, cf_built.cables, cf_built.hoses),
        service_seconds=service_seconds(SERVICED, "midplane", moves),
        cf_service_seconds=service_seconds(SERVICED, "cabled", moves),
        mates_disturbed=disturbed(SERVICED, "midplane") if moves else 0,
        cf_cables_disturbed=disturbed(SERVICED, "cabled") if moves else 0,
        cf_hoses_disturbed=hoses_disturbed(SERVICED, "cabled") if moves else 0,
        cf_ghosts=ghosts(cf.mated),
        cf_ghosts_disturbed=module_ghosts(SERVICED) if moves else [],
        unverified_mates=now.unverified,
        tray_tested=i >= PHASES.index("test"),
        tray_in_rack=i >= PHASES.index("insert"),
        tray_serving=phase in ("run", "returned"),
        elapsed_seconds=elapsed,
        cycle_cost=cost,
    )


# Illustrative clock, in seconds since the kit was laid out. The assembly
# steps follow the seat model and end at 120 s (six parts at 20 s), which is
# the model's figure and not NVIDIA's five minutes or one minute. The test
# (30 minutes), the rack steps and the 90 days of service before the fault
# are stand-ins; none is published.
_T_BUILT = PARTS * SEAT_SECONDS
_T_TESTED = _T_BUILT + 1_800
_T_INSERTED = _T_TESTED + 300
_T_CABLED = _T_INSERTED + 300
_T_RUNNING = _T_CABLED + 300
_T_FAULT = _T_RUNNING + 90 * 86_400
_T_PULLED = _T_FAULT + 900
_T_RETURNED = _T_PULLED + 320


def simulate() -> list[AssembleState]:
    """One compute tray, assembled then serviced, as pure data."""
    return with_wear([
        _state(
            step=0,
            phase="kit",
            label="Kitted: six parts, nothing seated",
            description=L(
                novice=(
                    "On the bench is an empty metal tray and six parts to "
                    "go in it. One is the middle part, which holds a "
                    "circuit board called the midplane and the pipework "
                    "for cooling liquid. Two are large processor boards. "
                    "Three are the parts that fill the bays at the front, "
                    "and between them they carry eight network cards and "
                    "one card with a processor of its own. Look for what "
                    "is missing from the kit. There is no bag of cables "
                    "and no coil of hose. In the tray this one replaces, "
                    "the parts were joined by 43 separate cables, by the "
                    "count of NVIDIA's chief executive, and a person had "
                    "to route and plug each one. Every counter reads "
                    "zero. This list of six parts follows a drawing "
                    "NVIDIA published in October 2026. An earlier version "
                    "of this model showed fifteen parts, and the "
                    "published drawing did not support it. The tray is "
                    "one of 18 that go into a rack NVIDIA sells as Vera "
                    "Rubin NVL72. NVIDIA first announced that rack under "
                    "the name NVL144, and the two names mean the same "
                    "machine."
                ),
                plain=(
                    "An empty tray chassis and its kit: the manifold and "
                    "midplane assembly, two superchip modules and three "
                    "front bay modules, six parts in all. The kit holds "
                    "no cables and no hoses. Nothing is seated and every "
                    "counter is zero. The part list follows the example "
                    "fanless tray in NVIDIA's MGX 1.2 specification. "
                    "NVIDIA's Jensen Huang put the Blackwell-generation "
                    "tray at 43 cables. The rack this tray belongs to "
                    "ships as Vera Rubin NVL72; it was first announced as "
                    "NVL144."
                ),
                standard=(
                    "The kit for one compute tray is laid out: a chassis "
                    "with its busbar clip and its coolant run to the rear "
                    "couplings already fixed in it, one manifold and "
                    "midplane assembly, two Vera Rubin superchip modules "
                    "and three front bay modules. That is six parts to "
                    "seat, and the ledger is empty: none of the 10 "
                    "internal mates exists yet. What the kit does not "
                    "contain is the point. There is no cable harness and "
                    "no hose set. NVIDIA describes this tray as "
                    "'cable-free, hose-free, and fanless', and Jensen "
                    "Huang contrasted it with 43 cables in the Blackwell "
                    "tray. The part list is the example fanless compute "
                    "tray in the MGX 1.2 specification NVIDIA contributed "
                    "to the Open Compute Project (Figure 20): two host "
                    "processor modules, a manifold and midplane assembly, "
                    "and front bays B, C and B. That document does not "
                    "name Vera Rubin and leaves module designs out, so "
                    "the bay contents are NVIDIA's totals from its own "
                    "pages (eight ConnectX-9, one BlueField-4) divided "
                    "four, one, four by this twin. The rack is Vera Rubin "
                    "NVL72, announced in March 2025 as NVL144. NVIDIA "
                    "said it was ramping into full production in May 2026 "
                    "and reported in November 2026 that the rack had "
                    "shipped."
                ),
                technical=(
                    "Kit: chassis (busbar clip and manifold run fixed), "
                    "manifold and midplane assembly, 2 superchip modules "
                    "(HPMs), 3 front bay modules (Bay B, Bay C, Bay B). 6 "
                    "parts to seat; ledger 0 of 10 internal mates. No "
                    "harness, no hoses in the kit. Part list per MGX 1.2 "
                    "section 5.5, Figure 20; bay contents 4 / DPU / 4 are "
                    "the twin's split of NVIDIA's 8 ConnectX-9 and 1 "
                    "BlueField-4. NVIDIA: 'cable-free, hose-free, and "
                    "fanless'; Blackwell tray 43 cables (Huang)."
                ),
                expert=(
                    "Kit of 6 parts (MGX 1.2 example tray), ledger 0/10. "
                    "No harness, no hoses. Blackwell tray: 43 cables "
                    "(Huang)."
                ),
            ),
            active=[],
            elapsed=0,
        ),
        _state(
            step=1,
            phase="midplane",
            label="Manifold and midplane assembly seated",
            description=L(
                novice=(
                    "The first part goes in: one assembly that sits "
                    "across the middle of the tray, in the strip where an "
                    "older tray had a row of fans. It has sockets and "
                    "liquid couplings facing both ways. Inside its "
                    "circuit board are thin copper paths that do the job "
                    "cables would do, carrying signals from one socket to "
                    "another. Its pipework does the job hoses would do. "
                    "Nothing is plugged into it yet, so the count of "
                    "joints is still zero. The model allows twenty "
                    "seconds for placing each part. Nobody timed that "
                    "with a stopwatch. It is a round figure left over "
                    "from an earlier version of this model, so six parts "
                    "will add up to two minutes on this clock, where "
                    "NVIDIA has said five minutes and, later, one minute."
                ),
                plain=(
                    "The manifold and midplane assembly is seated across "
                    "the middle of the tray. It carries blind-mate "
                    "connectors for signals and blind-mate quick "
                    "disconnects for liquid, and replaces both the cable "
                    "harness and the hose set. One part is seated and no "
                    "mate exists yet. The model charges 20 seconds per "
                    "seated part, an illustrative figure that is not "
                    "fitted to any NVIDIA number."
                ),
                standard=(
                    "The manifold and midplane assembly is fixed across "
                    "the tray, between where the front bays and the "
                    "processor modules will sit. The MGX 1.2 "
                    "specification puts it in what it calls the "
                    "Integrated Cooling and IO Zone, the strip that held "
                    "fans in the hybrid-cooled tray, and says it 'hosts "
                    "the blind mate MQD interfaces to distribute liquid "
                    "to the modules and blind mate IO connectors to "
                    "distribute IO and management signals between "
                    "modules and HPMs'. So the routing a harness would "
                    "carry is copper inside its board, and the plumbing "
                    "a hose set would carry is its manifold. One part is "
                    "seated and the ledger is still empty, because this "
                    "is what things mate to. The time model adds 20 "
                    "seconds per seated part. That constant is "
                    "illustrative. It was once fitted so that a "
                    "fifteen-part list totalled NVIDIA's five minutes; "
                    "the list changed and the constant was left alone, "
                    "so six seats will make 120 seconds, which is "
                    "nobody's published figure. The same seat in the "
                    "cabled counterfactual costs the same 20 seconds; "
                    "the two only diverge when something needs joining."
                ),
                technical=(
                    "Manifold and midplane assembly seated in the "
                    "Integrated Cooling and IO Zone (MGX 1.2 section "
                    "5.5): blind-mate IO connectors and MQD liquid "
                    "interfaces, both faces. partsSeated 1, "
                    "internalMates 0. Seat model: 20 s per part "
                    "(illustrative, not refitted; 6 parts = 120 s). "
                    "Counterfactual identical so far."
                ),
                expert=(
                    "Assembly in. 1 part, 0 mates, 20 s. Counterfactual "
                    "level."
                ),
            ),
            active=["midplane"],
            elapsed=1 * SEAT_SECONDS,
        ),
        _state(
            step=2,
            phase="compute",
            label="Superchip modules mated",
            description=L(
                novice=(
                    "Now the two big processor boards go in from the "
                    "back. Each one carries two graphics processors and "
                    "one ordinary processor, with about 17,000 small "
                    "components by NVIDIA's count. Each board makes two "
                    "joints as it slides home, and nobody plugs in a "
                    "cable or a hose to make them. One is a plug into "
                    "the midplane, and it carries data and a health "
                    "signal. The other is a coupling for cooling liquid "
                    "that seals itself. A joint like this is called a "
                    "blind mate, because the two halves find each other "
                    "on guides without anyone seeing them meet. That "
                    "makes four joints so far and still no cables. Now "
                    "look at the second counter, the one that asks what "
                    "this tray would need if it were joined the old way. "
                    "It reads four cables and four hoses. The two "
                    "counters have started to move apart."
                ),
                plain=(
                    "The two Vera Rubin superchip modules slide in from "
                    "the rear. Each makes an IO blind mate (data and "
                    "management in one connector) and a liquid blind "
                    "mate to the manifold and midplane assembly. The "
                    "ledger holds four mates. Internal cables and hoses "
                    "are still zero. The counterfactual needs two cables "
                    "and two hoses per module here, so it stands at four "
                    "cables and four hoses, and has spent 940 more "
                    "seconds fitting them."
                ),
                standard=(
                    "The two Vera Rubin superchip modules are seated "
                    "from the rear, each carrying two Rubin GPUs and one "
                    "Vera CPU. The specification calls boards in this "
                    "position host processor modules and shows two. Each "
                    "makes two mates in one motion. A blind mate is a "
                    "connector pair that aligns itself on guide features "
                    "as the part slides home, so nobody has to see or "
                    "reach the joint. The IO mate carries the module's "
                    "data links to the front bays and its management "
                    "signals. The liquid mate joins the module's cold "
                    "plates to the manifold through a quick disconnect, "
                    "which is what 'hose-free' means inside the tray. "
                    "The ledger now holds four internal mates, and the "
                    "count of cables and hoses among them is zero. The "
                    "counterfactual prices the same joins as discrete "
                    "parts: one cable per signal medium, so two per "
                    "module, and a supply and a return hose per liquid "
                    "join. It has reached four cables and four hoses, at "
                    "140 seconds a cable and 95 seconds a hose. Two "
                    "things are not mated yet. The NVLink connectors on "
                    "each module's rear edge meet the rack's spine when "
                    "the tray is inserted. And the path that brings "
                    "power from the busbar clip to these modules is not "
                    "in the ledger at all, because the specification "
                    "text does not describe it."
                ),
                technical=(
                    "2 superchip modules (HPMs; 2 Rubin GPUs + 1 Vera "
                    "CPU each), rear-installed: per module one IO blind "
                    "mate (data, management) and one liquid blind mate "
                    "(MQD) to the manifold and midplane assembly. "
                    "Ledger +4, internalMates 4, cables 0, hoses 0. "
                    "Counterfactual: 2 cables + 2 hoses per module, now "
                    "4 cables, 4 hoses, +940 s. Rear NVLink connectors "
                    "unmated until insert. Busbar-to-HPM power path "
                    "unpublished, uncounted."
                ),
                expert=(
                    "+4 mates (2 IO, 2 liquid). Total 4, cables 0. "
                    "Counterfactual 4 cables, 4 hoses."
                ),
            ),
            active=SUPERCHIP_IDS + ["midplane"],
            elapsed=3 * SEAT_SECONDS,
            cost=2,
        ),
        _state(
            step=3,
            phase="frontbays",
            label="Front bays filled: every module on the midplane",
            description=L(
                novice=(
                    "Three parts go into the bays at the front of the "
                    "tray. In this model the two outer ones each hold "
                    "four network cards, and the middle one holds a card "
                    "with its own processor for network and security "
                    "chores. Each part slides in until it meets the "
                    "middle assembly, and each makes the same two joints "
                    "the big boards made: a plug for signals and a "
                    "coupling for cooling liquid. This tray has no fans, "
                    "so even the front parts are cooled by liquid. That "
                    "is six more joints, ten in all, and every one was "
                    "made by pushing a part into place. The tray is "
                    "built. By the model's clock it took 120 seconds. "
                    "The old-way counter has reached 10 cables and 10 "
                    "hoses, and its clock reads a little over 41 "
                    "minutes. Do not read those two times as NVIDIA's. "
                    "NVIDIA has said five minutes, and once one minute, "
                    "for the new tray, and between an hour and a half "
                    "and two hours for the old one. This model's old-way "
                    "count is low because it leaves out power wiring, "
                    "which is not published, and counts one cable where "
                    "four cards would need several. What the model adds "
                    "is the reason for the gap: every second of it is a "
                    "cable or a hose."
                ),
                plain=(
                    "The three front bay modules are seated: two Type B "
                    "bays drawn with four ConnectX-9 SuperNICs each, and "
                    "the Type C bay drawn with the BlueField-4 DPU. Each "
                    "makes an IO blind mate and a liquid blind mate to "
                    "the assembly. The ledger is complete at 10 internal "
                    "mates, with no cable and no hose among them. "
                    "Assembly time is 6 seats at 20 seconds, 120 "
                    "seconds. The counterfactual stands at 10 cables and "
                    "10 hoses and 2,470 seconds. Both times are the "
                    "model's own. NVIDIA's are five minutes (and once "
                    "one minute) against 'more than 1.5 hours' to "
                    "'nearly two hours'. Three bays is the published "
                    "example layout; which cards sit in which bay is the "
                    "twin's choice."
                ),
                standard=(
                    "The front bays are filled. The published example "
                    "tray has three, Bay B, Bay C and Bay B, and the "
                    "specification gives fanless bays 'blind mate liquid "
                    "cooling through MQD-03 quick disconnects and the "
                    "MGX IO connector'. NVIDIA says the tray's front "
                    "bays hold eight ConnectX-9 SuperNICs and one "
                    "BlueField-4 DPU and connect through the midplane. "
                    "How they are divided is not published; this drawing "
                    "puts four SuperNICs in each Type B bay and the DPU "
                    "in the Type C bay. Six more mates close the "
                    "internal ledger at 10: five IO mates and five "
                    "liquid mates, one of each per module. Internal "
                    "cables in the tray, counted from the joins of those "
                    "10 entries, is zero. Assembly time is exact "
                    "arithmetic: 6 parts at 20 seconds is 120 seconds. "
                    "The counterfactual ran the same ledger with every "
                    "signal medium as a cable and every liquid join as "
                    "two hoses: 10 cables, 10 hoses, and 120 + 10 x 140 "
                    "+ 10 x 95 = 2,470 seconds. Neither total is "
                    "NVIDIA's. The earlier version of this twin had 300 "
                    "and 6,000 seconds, because its constants had been "
                    "fitted to NVIDIA's five minutes and to the roughly "
                    "100 minutes StorageReview reported. Its part list "
                    "was wrong, the list was rebuilt, and the constants "
                    "were not refitted to hide the change. NVIDIA's own "
                    "figures are five minutes, later 'one minute', "
                    "against 'more than 1.5 hours', 'two hours' and "
                    "'nearly two hours'. The 10 cables is this model's "
                    "count and it is a floor: it has no power wiring and "
                    "one cable per module per medium. NVIDIA's count for "
                    "the actual Blackwell tray is 43."
                ),
                technical=(
                    "3 front bay modules seated (Bay B, Bay C, Bay B per "
                    "MGX 1.2; contents 4 ConnectX-9 / BlueField-4 / 4 "
                    "ConnectX-9 are the twin's split of NVIDIA's "
                    "totals). Each: IO blind mate + MQD-03 liquid blind "
                    "mate. Ledger closed: 5 IO + 5 liquid = 10 internal "
                    "mates; internalCablesInTray 0. assemblySeconds = 6 "
                    "x 20 = 120. Counterfactual: 10 cables, 10 hoses, "
                    "120 + 10 x 140 + 10 x 95 = 2,470 s. Constants "
                    "illustrative, not refitted; NVIDIA: 5 min or 1 min "
                    "vs >1.5 h to nearly 2 h. Blackwell tray is 43 "
                    "cables per NVIDIA; the model omits power wiring."
                ),
                expert=(
                    "+6 mates, ledger closed at 10, cables 0, 120 s. "
                    "Counterfactual 10 cables + 10 hoses, 2,470 s. "
                    "Illustrative, unfitted."
                ),
            ),
            active=FRONT_BAY_IDS + ["midplane"],
            elapsed=_T_BUILT,
            cost=3,
        ),
        _state(
            step=4,
            phase="test",
            label="Every mate verified",
            description=L(
                novice=(
                    "This is the slowest step, and it is the price of "
                    "building a tray this way. A person who plugs in a "
                    "cable can see it click and give it a tug. A blind "
                    "joint is hidden behind the part that made it, and "
                    "each plug has hundreds of tiny pins. If one pin is "
                    "bent, nobody can see it. A liquid coupling that has "
                    "not quite closed is just as hidden. So the finished "
                    "tray goes on a test stand. Each of the five parts "
                    "is asked to answer through the midplane, data is "
                    "sent across every link, and the cooling path is put "
                    "under pressure to check that none of the five "
                    "couplings leaks. NVIDIA has not said how its "
                    "factories test these trays or how long it takes. "
                    "The half hour shown here is a guess, and it is far "
                    "longer than the two minutes of building. No part is "
                    "added in this step, so the joint counters do not "
                    "move."
                ),
                plain=(
                    "The longest stage. A blind mate cannot be inspected "
                    "by eye, so the assembled tray is tested: every "
                    "module detected over the management path, every "
                    "data link exercised, and the coolant path "
                    "pressure-tested across its five quick disconnects. "
                    "NVIDIA has not published the test procedure or its "
                    "duration. The 30 minutes here is illustrative and "
                    "is not part of any assembly figure. The ledger does "
                    "not change."
                ),
                standard=(
                    "The longest stage in the trace, and the honest cost "
                    "of a tray with no cables. A cable is a joint a "
                    "person can see, feel and reseat. A blind mate is "
                    "made out of sight, across hundreds of contacts per "
                    "connector, and its alignment depends on tolerances "
                    "in the chassis, the assembly and every module. The "
                    "work that left the assembler's hands went into "
                    "precision and into test. So the assembled tray is "
                    "verified as a unit: each of the five modules is "
                    "detected over its management path, every data link "
                    "is trained and exercised, and the coolant path is "
                    "pressure-tested across its five quick disconnects. "
                    "Ten mates are checked and none is added. Liquid is "
                    "half of them. On the earlier, wrong part list it "
                    "was two of sixteen, so the rebuilt tray makes the "
                    "leak check a larger share of what a blind tray has "
                    "to prove. There is a second cost the test also "
                    "guards against. With a harness, a bad link can be "
                    "one cable. Here the routing and the plumbing are "
                    "one assembly, and a fault in it is a fault in the "
                    "tray. NVIDIA has not published how trays are tested "
                    "or for how long, so the 30 minutes shown is "
                    "illustrative and the content of the test is the "
                    "twin's reading. It is not counted in NVIDIA's five "
                    "minutes, and nothing NVIDIA has said suggests it "
                    "should be."
                ),
                technical=(
                    "Max-dwell stage. Tray verified as a unit: 5 modules "
                    "detected over management, data links trained and "
                    "exercised, coolant path pressure-tested across 5 "
                    "quick disconnects. 10 mates checked, ledger "
                    "unchanged, trayTested true. Procedure and duration "
                    "unpublished (30 min illustrative, outside the 120 "
                    "s). The assembly is a single point of failure for "
                    "signals and cooling."
                ),
                expert=(
                    "Max dwell: 10 blind mates, 5 of them liquid, proven "
                    "by test, not by eye. Ledger unchanged. Procedure "
                    "unpublished."
                ),
            ),
            active=IN_TRAY,
            elapsed=_T_TESTED,
            cost=6,
        ),
        _state(
            step=5,
            phase="insert",
            label="Tray pushed into the rack",
            description=L(
                novice=(
                    "The tested tray is slid into the rack, a cabinet "
                    "that holds 18 of them. As it reaches the back, four "
                    "more joints make themselves. A clip on the back of "
                    "the tray grips a metal bar that carries electricity "
                    "up the rack. Each of the two big boards plugs into "
                    "the spine, the bundle of copper cables at the back "
                    "that links every graphics processor in the rack to "
                    "every other. And the tray's cooling pipe couples to "
                    "the rack's pipes. Those spine cables are worth a "
                    "second look: NVIDIA says there are about 5,000 of "
                    "them. They arrive as four ready-made blocks, "
                    "already tested. So this rack is full of cables. "
                    "They are just not inside the tray, and nobody plugs "
                    "them in one at a time."
                ),
                plain=(
                    "The tray slides into the rack and four edge mates "
                    "are made in one motion: the busbar clip onto the "
                    "busbar, each superchip module onto the NVLink "
                    "spine, and the tray's coolant run onto the rack "
                    "manifold. None of these is inside the tray, so they "
                    "are counted separately. The spine itself holds "
                    "about 5,000 copper cables in four preassembled "
                    "cartridges, by NVIDIA's count. The rack has cables; "
                    "the tray does not."
                ),
                standard=(
                    "The tray is pushed into its slot and meets the "
                    "rack. Four edge mates are made in one motion: the "
                    "busbar clip grips the busbar, the two superchip "
                    "modules mate to the NVLink spine, and the tray's "
                    "coolant run couples to the rack manifold. The twin "
                    "counts these apart from the tray's 10 internal "
                    "mates, because the claim under test is about the "
                    "inside of the tray. Two cautions belong here. "
                    "First, the rack is not cable-free: NVIDIA builds "
                    "the spine from four preintegrated cartridges "
                    "holding about 5,000 copper cables. The cabling was "
                    "moved into a part that is built and tested once, "
                    "the same move DellPowerRack/ makes for a whole "
                    "rack. Second, sources differ on the tray's edge. "
                    "NVIDIA's description is blind-mate throughout, and "
                    "its MGX 1.2 specification shows how the coolant "
                    "join is made: quick-disconnect fittings on the "
                    "tray, held in a spring-loaded float mechanism, push "
                    "into sockets on the rack manifold. StorageReview's "
                    "report from the January 2026 launch says two "
                    "liquid hoses are the tray's only external "
                    "connections, and a Fast Company article, read only "
                    "through a search summary, quotes an NVIDIA engineer "
                    "saying a power and a network cable remain. "
                    "Whichever wording is right, none of them is inside "
                    "the tray. Coolant is joined here, before the tray "
                    "carries any load, the order DellPowerEdgeXE9712/ "
                    "dwells on."
                ),
                technical=(
                    "Tray inserted: 4 edge blind mates in one motion "
                    "(busbar clip, 2 NVLink to the spine, coolant to the "
                    "manifold). edgeMates 4, counted apart from the 10 "
                    "internal. Spine: 4 cartridges, about 5,000 copper "
                    "cables (NVIDIA). Coolant edge per MGX 1.2: UQD-08 "
                    "fittings in a float mechanism, blind-mated to the "
                    "rack manifold. Press wording differs (two external "
                    "hoses per StorageReview; a power and a network "
                    "cable per Fast Company, unopened); none is internal."
                ),
                expert=(
                    "Insert: +4 edge mates (busbar, 2 NVLink, coolant). "
                    "Spine about 5,000 cables in 4 cartridges. Internal "
                    "still 0."
                ),
            ),
            active=["busbar-clip", "manifold"] + SUPERCHIP_IDS + RACK_SIDE,
            elapsed=_T_INSERTED,
            cost=2,
        ),
        _state(
            step=6,
            phase="fabric",
            label="Network cables plugged at the faceplate",
            description=L(
                novice=(
                    "Now a person does plug in cables, nine of them, and "
                    "the model counts them openly. Each of the eight "
                    "network cards and the processor card has a socket "
                    "on the front of the tray, and a cable from the "
                    "data centre's network plugs into each one. That is "
                    "four cables on each outer bay and one on the middle "
                    "bay. These cables connect this rack to other racks, "
                    "so they have to exist. They are on the outside of "
                    "the tray's front panel. The counter for cables on "
                    "the faceplate goes to nine. The counter for cables "
                    "inside the tray stays at zero. Keeping both on "
                    "screen is the honest way to show what 'cable-free' "
                    "does and does not mean."
                ),
                plain=(
                    "Nine scale-out network cables are plugged into the "
                    "faceplate: four on each Type B bay, one per "
                    "SuperNIC, and one on the Type C bay for the DPU. "
                    "They are real cables, plugged by hand, and the "
                    "faceplate counter reads nine. They sit outside the "
                    "tray and belong to the rack's network, so internal "
                    "cables in the tray is still zero. One cable per "
                    "card is the drawing's count; a real port layout may "
                    "differ."
                ),
                standard=(
                    "The scale-out network is connected at the "
                    "faceplate: one cable for each of the eight "
                    "ConnectX-9 SuperNICs and one for the BlueField-4, "
                    "nine in this drawing, four on each Type B bay and "
                    "one on the Type C bay. These are cables in every "
                    "sense, routed and plugged by a person, and the "
                    "twin counts them where they are, outside the tray, "
                    "on a counter that is not zero. They join this rack "
                    "to others over Ethernet or InfiniBand, the fabric "
                    "that DellPowerSwitchSN6000/ and DellQuantumX800/ "
                    "model, and they stay with the rack when a tray is "
                    "withdrawn. One cable per card is the drawing's "
                    "stand-in; NVIDIA's port counts per card were not "
                    "taken from a specification. The internal ledger is "
                    "untouched at 10 mates and no cables."
                ),
                technical=(
                    "9 faceplate cables plugged (8 ConnectX-9, 1 "
                    "BlueField-4; 4 + 1 + 4 across the bays; one per "
                    "card is the drawing's count). faceplateCables 9, "
                    "external to the tray. internalCablesInTray 0, "
                    "internalMates 10."
                ),
                expert=(
                    "+9 faceplate cables, external. Internal cables 0."
                ),
            ),
            active=FRONT_BAY_IDS + ["fabric"],
            elapsed=_T_CABLED,
            cost=2,
        ),
        _state(
            step=7,
            phase="run",
            label="Running: no cable inside the tray",
            description=L(
                novice=(
                    "The tray is working. Read the counters together. "
                    "Inside the tray there are ten joints, and the "
                    "number of cables among them is zero. So is the "
                    "number of hoses. The model did not just write those "
                    "zeros down: it went through the list of joints and "
                    "counted. Run the same count on the same parts "
                    "joined the old way and it gives 10 cables and 10 "
                    "hoses. At the back, four joints connect the tray to "
                    "the rack. At the front, nine network cables are "
                    "plugged in. NVIDIA's claim is that a tray like this "
                    "is put together in five minutes where the last one "
                    "took nearly two hours. The model cannot prove that, "
                    "and its own clock gives different numbers. It can "
                    "show where such a difference would come from: "
                    "cables and hoses that nobody has to route, fit and "
                    "get wrong. One thing the count leaves out: how "
                    "electrical power reaches the parts inside the tray. "
                    "That is not published, so for that path you have "
                    "NVIDIA's word and not this model's count."
                ),
                plain=(
                    "The tray is in service. The internal ledger reads "
                    "10 mates and zero cables, counted from the joins. "
                    "The same ledger under the cabled design reads 10 "
                    "cables and 10 hoses. At the edge are four rack "
                    "mates and nine faceplate cables. Assembly took 120 "
                    "seconds in the model against 2,470 for the "
                    "counterfactual, and neither is NVIDIA's figure. "
                    "The zero is a statement about the tray, not the "
                    "rack, and the tray's internal power path is not in "
                    "the count."
                ),
                standard=(
                    "The tray is carrying load, and the ledger is the "
                    "result. Ten internal mates are in place, five for "
                    "IO and five for liquid, and the count of cables "
                    "among them is zero, as it has been on every step. "
                    "The number is derived: the engine sums the cables "
                    "each mated join needs under the midplane design, "
                    "and the same function under the cabled design "
                    "returns 10 cables and 10 hoses for the same "
                    "modules. Around the tray the picture is complete "
                    "and not cable-free: four blind mates to the rack, "
                    "nine network cables on the faceplate, and about "
                    "5,000 copper cables in the spine behind. NVIDIA's "
                    "claims are that the tray is 'cable-free, hose-free, "
                    "and fanless', and that assembly fell from nearly "
                    "two hours to five minutes, 'up to 20x faster'. In "
                    "January 2026 NVIDIA wrote 'up to 18x' and 'more "
                    "than 1.5 hours', Jensen Huang said two hours, and "
                    "StorageReview reported about 100 minutes. In July "
                    "2026 an NVIDIA blog post said 'from hours to one "
                    "minute'. The model's 120 and 2,470 seconds are "
                    "none of those and prove nothing about them. The "
                    "part list they are computed from is the published "
                    "example tray; the seconds per seat, cable and hose "
                    "are illustrative. What the model contributes is the "
                    "mechanism: in the time ledger, every second of the "
                    "difference is a cable or a hose. What it cannot "
                    "check is the power path inside the tray, which the "
                    "specification text does not describe and the "
                    "ledger does not hold."
                ),
                technical=(
                    "In service. Internal: 10 mates (5 IO, 5 liquid), "
                    "internalCablesInTray 0, counted. Same ledger, "
                    "cabled design: 10 cables, 10 hoses. Edge: 4 rack "
                    "mates, 9 faceplate cables; spine about 5,000 "
                    "cables. assemblySeconds 120 vs 2,470 (illustrative "
                    "constants, not fitted; NVIDIA says 5 min or 'one "
                    "minute' vs >1.5 h, two hours, nearly two hours, "
                    "'up to 18x' and 'up to 20x'). In-tray power path "
                    "uncounted."
                ),
                expert=(
                    "Serving. 10 mates, 0 internal cables (ledgered); "
                    "counterfactual 10 + 10 hoses. Edge 4 mates, 9 "
                    "cables. 120 s vs 2,470 s, illustrative."
                ),
            ),
            active=EVERYTHING,
            elapsed=_T_RUNNING,
            cost=2,
        ),
        _state(
            step=8,
            phase="fault",
            label="One SuperNIC reports errors",
            description=L(
                novice=(
                    "Three months later, in this made-up story, one of "
                    "the eight network cards starts making errors. The "
                    "tray's management system notices, because the "
                    "midplane carries health signals from every part, "
                    "and it names where the card is: the left bay at the "
                    "front. In this model the card cannot come out by "
                    "itself. It is one of four inside the part that "
                    "fills that bay, so the whole part will be swapped. "
                    "The operators move the tray's work elsewhere, "
                    "because NVIDIA says a compute tray has to be taken "
                    "offline for maintenance. Nothing has been unplugged "
                    "yet, so every joint counter is unchanged. The "
                    "ninety days and the failed card are invented for "
                    "the example. NVIDIA has published no failure rates "
                    "for these parts."
                ),
                plain=(
                    "After 90 illustrative days, a ConnectX-9 in the "
                    "left front bay reports link errors. The bay is "
                    "identified over the midplane's management signals, "
                    "and the tray's workload is drained, since NVIDIA "
                    "says a compute tray must be offline for "
                    "maintenance. No join has been touched, so the "
                    "ledger is unchanged. The fault and its timing are a "
                    "scenario; no failure data for these modules is "
                    "published."
                ),
                standard=(
                    "The service half of the trace begins with a "
                    "scenario: after 90 days, one ConnectX-9 in the left "
                    "front bay starts reporting link errors. The "
                    "assembly distributes management signals between the "
                    "modules and the processor modules, so the fault is "
                    "named by bay without opening the tray, and the "
                    "operators drain the tray's workload. The unit that "
                    "will be changed is the bay module, with all four of "
                    "its cards, because in the published layout a bay is "
                    "the thing with a lever and a connector; whether a "
                    "single card can be changed inside it is not "
                    "published. The ledger has not moved: 10 internal "
                    "mates, four rack mates, nine faceplate cables. "
                    "NVIDIA describes health checks on Rubin GPUs that "
                    "do not disturb running work and NVLink switch trays "
                    "that can be replaced while the rack runs. For the "
                    "compute tray its January 2026 developer blog is "
                    "explicit: 'the compute tray must be taken offline "
                    "during maintenance'. The trace follows that and "
                    "stops the tray's work first. The fault, the bay "
                    "chosen and the 90 days are invented for the "
                    "example."
                ),
                technical=(
                    "Scenario: a ConnectX-9 in bay-left reports link "
                    "errors at t = 90 days (illustrative). Bay "
                    "identified over the assembly's management signals; "
                    "workload drained, trayServing false. Ledger "
                    "unchanged (10 internal, 4 edge, 9 faceplate). "
                    "Replaceable unit taken to be the bay module (the "
                    "twin's reading). NVIDIA: 'the compute tray must be "
                    "taken offline during maintenance'; the trace "
                    "drains first."
                ),
                expert=(
                    "A NIC in bay-left faults (scenario). Drained. "
                    "Ledger unchanged."
                ),
            ),
            active=[SERVICED, "midplane"],
            elapsed=_T_FAULT,
            cost=2,
        ),
        _state(
            step=9,
            phase="service",
            label="Failed module pulled",
            description=L(
                novice=(
                    "A technician unplugs the four network cables on the "
                    "front of the left bay, then pulls the part straight "
                    "out. Its plug and its liquid coupling leave the "
                    "middle assembly as it goes, and the coupling seals "
                    "itself. Two joints inside the tray are undone, so "
                    "the count drops from ten to eight, and the cables "
                    "on the front drop from nine to five. In the model "
                    "the pull takes twenty seconds. In the old-way "
                    "version, the same part would have two cables to "
                    "trace and unplug and two hoses to clamp off and "
                    "remove inside the tray, and the model's clock for "
                    "that reads a little over eight minutes. NVIDIA has "
                    "given no time for swapping a single part, so both "
                    "figures come from this model's own arithmetic. "
                    "Notice the cost that stayed: three good network "
                    "cards came out with the bad one, and four outside "
                    "cables had to be unplugged by hand."
                ),
                plain=(
                    "The technician unplugs the bay's four faceplate "
                    "cables and withdraws the bay module. Two internal "
                    "mates are broken, its IO connector and its liquid "
                    "quick disconnect: the ledger reads 8 mates and five "
                    "faceplate cables. The model charges one seat time, "
                    "20 seconds. The counterfactual must also undo the "
                    "module's two internal cables and two hoses: 20 + 2 "
                    "x 140 + 2 x 95 = 490 seconds. NVIDIA has not "
                    "published a per-module service time; these come "
                    "from illustrative constants. That the tray stays in "
                    "the rack for a front-bay swap, and that the bay is "
                    "the unit swapped, are the twin's reading."
                ),
                standard=(
                    "The failed module comes out. Its four faceplate "
                    "cables are unplugged and left hanging in the rack, "
                    "and the bay module is withdrawn on its lever, which "
                    "breaks exactly two internal joins: its IO blind "
                    "mate and its liquid quick disconnect, both to the "
                    "manifold and midplane assembly. The ledger reads 8 "
                    "internal mates and five faceplate cables. No other "
                    "module is touched, because no other module shares "
                    "a connector with it. The time is the seat model run "
                    "backwards: one pull, 20 seconds. The counterfactual "
                    "has to disturb two cables and two hoses to free the "
                    "same module, and by the same constants takes 20 + "
                    "2 x 140 + 2 x 95 = 490 seconds, before counting the "
                    "time to slide the tray out and open it, which the "
                    "model leaves out. Neither clock counts the four "
                    "faceplate cables, which are unplugged by hand in "
                    "both designs. NVIDIA claims faster serviceability "
                    "in the same breath as faster assembly ('up to 20x "
                    "faster assembly and serviceability', and earlier "
                    "'reduces service time by up to 18x') but gives no "
                    "per-module time, so these seconds are the twin's "
                    "arithmetic from illustrative constants. That the "
                    "tray stays in the rack while a front bay module is "
                    "changed is the twin's reading of NVIDIA's 'front "
                    "modular bays'. The published layout also sets the "
                    "price of that convenience: a bay is wide, so one "
                    "failed card takes three working ones out with it. "
                    "The earlier version of this twin swapped a single "
                    "card and disturbed one mate. That module did not "
                    "match the published tray."
                ),
                technical=(
                    "bay-left withdrawn: 4 faceplate cables unplugged, 2 "
                    "internal blind mates broken (IO, liquid). "
                    "internalMates 8, faceplateCables 5, matesDisturbed "
                    "2. serviceSeconds 20 (one pull). Counterfactual: 2 "
                    "cables and 2 hoses disturbed, 20 + 2 x 140 + 2 x "
                    "95 = 490 s, tray access time and faceplate cables "
                    "unmodelled. Per-module times unpublished; tray "
                    "staying racked and the bay as the replaceable unit "
                    "are the twin's reading."
                ),
                expert=(
                    "bay-left out: 8 mates, 5 faceplate cables, 20 s. "
                    "Counterfactual 2 cables + 2 hoses, 490 s."
                ),
            ),
            active=[SERVICED, "fabric"],
            elapsed=_T_PULLED,
            cost=2,
        ),
        _state(
            step=10,
            phase="returned",
            label="Replaced and back in service",
            description=L(
                novice=(
                    "A new part slides into the empty bay until it meets "
                    "the middle assembly, and the four network cables go "
                    "back into its front. The count of joints inside the "
                    "tray is ten again. The tray checks the new part and "
                    "returns to work. The whole swap took forty seconds "
                    "of hands-on time in the model, and it touched two "
                    "joints inside the tray. The old-way version would "
                    "have taken a little over sixteen minutes and "
                    "touched two cables and two hoses. Through the whole "
                    "story, from loose parts to repair, the counter for "
                    "cables inside the tray never left zero. There is a "
                    "limit worth knowing: if the middle assembly itself "
                    "failed, no quick swap would fix it, because every "
                    "other part plugs into it."
                ),
                plain=(
                    "The replacement bay module is seated and makes its "
                    "two blind mates; its four faceplate cables are "
                    "plugged back. The ledger is back to 10 internal "
                    "mates and nine faceplate cables, with 12 mating "
                    "actions in total. Hands-on service time is two seat "
                    "times, 40 seconds, against 980 seconds for the "
                    "counterfactual. Two mates were disturbed against "
                    "two cables and two hoses. Internal cables in the "
                    "tray is zero, as on every step. A fault in the "
                    "assembly would not be this cheap."
                ),
                standard=(
                    "The replacement bay module slides in and makes its "
                    "IO and liquid blind mates, the four faceplate "
                    "cables are plugged back, the new part is detected "
                    "over the management signals, and the tray returns "
                    "to service. The ledger is whole again: 10 internal "
                    "mates in place, 12 mating actions over the tray's "
                    "life so far, nine faceplate cables. The service "
                    "cost one pull and one seat, 40 seconds of hands-on "
                    "time, and disturbed two internal joins. The "
                    "counterfactual disturbed two cables and two hoses "
                    "twice over and took 2 x (20 + 2 x 140 + 2 x 95) = "
                    "980 seconds, 24.5 times as long by these "
                    "illustrative constants. Internal cables in the tray "
                    "reads zero, as it has on all eleven steps. The "
                    "trade should be stated plainly. Replacing a module "
                    "is cheap because each module's wiring and plumbing "
                    "end at its own connectors. Replacing the manifold "
                    "and midplane assembly is the opposite case: every "
                    "module must come out first, and the twin does not "
                    "model it. And the swap has a liquid joint in it "
                    "now, which the test stage exists to prove and which "
                    "this trace does not re-test. The modular idea is "
                    "the one DellPowerEdgeR770/ shows on a standard "
                    "server."
                ),
                technical=(
                    "Replacement seated: internalMates 10, "
                    "matesMadeTotal 12, faceplateCables 9, trayServing "
                    "true. serviceSeconds 2 x 20 = 40, matesDisturbed "
                    "2. Counterfactual 2 x (20 + 2 x 140 + 2 x 95) = "
                    "980 s, 2 cables and 2 hoses disturbed. "
                    "internalCablesInTray 0 on all 11 steps. Assembly "
                    "replacement and the post-swap leak check "
                    "unmodelled."
                ),
                expert=(
                    "Swap done: 40 s, 2 mates disturbed; counterfactual "
                    "980 s, 2 cables + 2 hoses. Internal cables 0 "
                    "throughout."
                ),
            ),
            active=EVERYTHING,
            elapsed=_T_RETURNED,
            cost=2,
        ),
    ])


# Sanity at import: the schedule seats every part exactly once.
assert sorted(p for parts in SEATS.values() for p in parts) == sorted(["midplane"] + MODULE_IDS)
