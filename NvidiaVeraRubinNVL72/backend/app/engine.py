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

Times are a three-constant model (seconds per seated part, per cable, per
hose) fitted to two assembly times: NVIDIA's five minutes for this tray and
the roughly 100 minutes StorageReview reported for the GB300 tray from
NVIDIA's CES 2026 launch. Everything else on the clock is illustrative;
NVIDIA has not published the tray's test procedure or any per-module
service time. NVIDIA does say the compute tray must be taken offline for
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
    NIC_IDS,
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
from .models import Arithmetic, AssembleState

PHASES = [
    "kit", "midplane", "power", "compute", "frontbays", "test",
    "insert", "fabric", "run", "fault", "service", "returned",
]

#: phase -> the parts seated in it. Every part appears once.
SEATS: dict[str, list[str]] = {
    "midplane": ["midplane"],
    "power": ["power-board"],
    "compute": list(SUPERCHIP_IDS),
    "frontbays": list(FRONT_BAY_IDS),
}

#: The module the service half of the trace replaces.
SERVICED = "nic-3"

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
    made = 0
    for phase in PHASES:
        for part in seats.get(phase, []):
            seated.append(part)
            for c in INTERNAL:
                if c.source == part:
                    mated.append(c)
                    made += 1
        if phase == "insert":
            mated.extend(RACK_MATES)
        if phase == "fabric":
            mated.extend(FACEPLATE)
        if phase == "service":
            # The failed module is out: its mate and its faceplate cable go.
            seated.remove(serviced)
            mated = [c for c in mated if c.source != serviced]
        if phase == "returned":
            seated.append(serviced)
            for c in connections_of(serviced):
                mated.append(c)
                if c.scope == "internal":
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
    )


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
        tray_tested=i >= PHASES.index("test"),
        tray_in_rack=i >= PHASES.index("insert"),
        tray_serving=phase in ("run", "returned"),
        elapsed_seconds=elapsed,
        cycle_cost=cost,
    )


# Illustrative clock, in seconds since the kit was laid out. The assembly
# steps follow the seat model and end at 300 s, NVIDIA's five minutes. The
# test (30 minutes), the rack steps and the 90 days of service before the
# fault are stand-ins; none is published.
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
    return [
        _state(
            step=0,
            phase="kit",
            label="Kitted: fifteen parts, nothing seated",
            description=L(
                novice=(
                    "On the bench is an empty metal tray and fifteen "
                    "parts to go in it: one circuit board called the "
                    "midplane, a power board, two large processor "
                    "modules, eight network cards, and three smaller "
                    "modules. Look for what is missing from the kit. "
                    "There is no bag of cables and no coil of hose. In "
                    "the tray this one replaces, the parts were joined by "
                    "43 separate cables, by the count of NVIDIA's chief "
                    "executive, and a person had to route and plug each "
                    "one. Every counter reads zero. The tray is one of 18 "
                    "that go into a rack NVIDIA sells as Vera Rubin "
                    "NVL72. NVIDIA first announced that rack under the "
                    "name NVL144, and the two names mean the same "
                    "machine."
                ),
                plain=(
                    "An empty tray chassis and its kit: the midplane, a "
                    "power board, two superchip modules and eleven "
                    "front-bay modules, fifteen parts in all. The kit "
                    "holds no cables and no hoses. Nothing is seated and "
                    "every counter is zero. NVIDIA's Jensen Huang put the "
                    "Blackwell-generation tray at 43 cables. The rack "
                    "this tray belongs to ships as Vera Rubin NVL72; it "
                    "was first announced as NVL144."
                ),
                standard=(
                    "The kit for one compute tray is laid out: a chassis "
                    "with its coolant rail already fitted, the PCB "
                    "midplane, the power entry board, two Vera Rubin "
                    "superchip modules and eleven front-bay modules. That "
                    "is fifteen parts to seat, and the ledger is empty: "
                    "none of the 16 internal mates exists yet. What the "
                    "kit does not contain is the point. There is no cable "
                    "harness and no hose set. NVIDIA describes this tray "
                    "as 'cable-free, hose-free, and fanless', and Jensen "
                    "Huang contrasted it with 43 cables in the Blackwell "
                    "tray. The module list here is partly NVIDIA's (two "
                    "superchips, eight ConnectX-9, one BlueField-4) and "
                    "partly the drawing's (the storage, management and "
                    "power modules). The rack is Vera Rubin NVL72, "
                    "announced in March 2025 as NVL144. NVIDIA said it "
                    "was ramping into full production in May 2026 and "
                    "reported in November 2026 that the rack had shipped."
                ),
                technical=(
                    "Kit: chassis with coolant rail, PCB midplane, power "
                    "entry board, 2 superchip modules, 11 front-bay "
                    "modules. 15 parts to seat; ledger 0 of 16 internal "
                    "mates. No harness, no hoses in the kit. NVIDIA: "
                    "'cable-free, hose-free, and fanless'; Blackwell tray "
                    "43 cables (Huang). Storage, management and power "
                    "modules are the drawing's."
                ),
                expert=(
                    "Kit of 15 parts, ledger 0/16. No harness, no hoses. "
                    "Blackwell tray: 43 cables (Huang)."
                ),
            ),
            active=[],
            elapsed=0,
        ),
        _state(
            step=1,
            phase="midplane",
            label="Midplane seated",
            description=L(
                novice=(
                    "The first part goes in: the midplane, a circuit "
                    "board that stands upright across the middle of the "
                    "tray like a wall. It has rows of sockets on both "
                    "sides. Inside the board are thin copper paths that "
                    "do the job cables would do, carrying electricity and "
                    "signals from one socket to another. Nothing is "
                    "plugged into it yet, so the count of joints is still "
                    "zero. The model allows twenty seconds for placing "
                    "each part. That figure was chosen so that all "
                    "fifteen parts add up to the five minutes NVIDIA "
                    "quotes; nobody timed it with a stopwatch."
                ),
                plain=(
                    "The midplane is seated across the middle of the "
                    "tray. It is a circuit board with connectors on both "
                    "faces, and its internal copper replaces the cable "
                    "harness. One part is seated and no mate exists yet. "
                    "The model charges 20 seconds per seated part, a "
                    "figure fitted so that fifteen parts total NVIDIA's "
                    "five minutes."
                ),
                standard=(
                    "The PCB midplane is fixed across the tray, between "
                    "where the front bays and the rear modules will sit. "
                    "It is the only part with connectors facing both "
                    "ways, and the routing a harness would carry (power "
                    "to every module, data between the superchips and the "
                    "front bays, a management signal to each slot) is "
                    "copper inside it. One part is seated and the ledger "
                    "is still empty, because the midplane is what things "
                    "mate to. The time model adds 20 seconds per seated "
                    "part. That constant is fitted, not measured: fifteen "
                    "seats make 300 seconds, the five minutes NVIDIA "
                    "gives for assembling this tray. The same seat in the "
                    "cabled counterfactual costs the same 20 seconds; the "
                    "two only diverge when something needs joining."
                ),
                technical=(
                    "Midplane seated between front bays and rear "
                    "modules; connectors on both faces, harness routing "
                    "in copper. partsSeated 1, internalMates 0. Seat "
                    "model: 20 s per part (fitted so 15 parts = 300 s, "
                    "NVIDIA's five minutes). Counterfactual identical so "
                    "far."
                ),
                expert=(
                    "Midplane in. 1 part, 0 mates, 20 s. Counterfactual "
                    "level."
                ),
            ),
            active=["midplane"],
            elapsed=1 * SEAT_SECONDS,
        ),
        _state(
            step=2,
            phase="power",
            label="Power board mated",
            description=L(
                novice=(
                    "The power board slides in behind the midplane until "
                    "its plug meets a socket on the board. That is the "
                    "first joint, and nobody plugged in a cable to make "
                    "it. This kind of joint is called a blind mate, "
                    "because the plug and socket find each other on guide "
                    "pins without anyone seeing them meet. Now look at "
                    "the second counter, the one that asks what this tray "
                    "would need if it were wired the old way. It reads "
                    "one: one cable, to carry power from this board. The "
                    "two counters have started to move apart."
                ),
                plain=(
                    "The power entry board slides in and blind-mates to "
                    "the midplane: its connector meets the board's on "
                    "guide pins, with no cable between them. The ledger "
                    "has its first mate. The cabled counterfactual needs "
                    "one cable for the same join and has already spent "
                    "140 more seconds, the model's fitted time for "
                    "routing and connecting a cable."
                ),
                standard=(
                    "The power entry board is pushed in from the rear "
                    "until it blind-mates to the midplane. A blind mate "
                    "is a connector pair that aligns itself on guide "
                    "features as the part slides home, so nobody has to "
                    "see or reach the joint. This is the ledger's first "
                    "entry: one internal mate, carrying power, and it is "
                    "not a cable. The counterfactual counts the same join "
                    "made the older way, as one power cable, and charges "
                    "140 seconds to route, dress and connect it. That "
                    "per-cable figure is fitted, like the seat time, so "
                    "that the cabled totals land on the roughly 100 "
                    "minutes reported for a GB300 tray at NVIDIA's "
                    "January 2026 launch. A separate power board is "
                    "the drawing's simplification; NVIDIA has not "
                    "published the tray's power stage."
                ),
                technical=(
                    "Power entry board blind-mates to the midplane: "
                    "ledger +1 internal (power). internalMates 1, "
                    "internalCablesInTray 0. Counterfactual: 1 cable, "
                    "+140 s (fitted per-cable time). Separate power board "
                    "is the drawing's."
                ),
                expert=(
                    "+1 blind mate (power). Counterfactual 1 cable, "
                    "+140 s."
                ),
            ),
            active=["power-board", "midplane"],
            elapsed=2 * SEAT_SECONDS,
        ),
        _state(
            step=3,
            phase="compute",
            label="Superchip modules mated",
            description=L(
                novice=(
                    "Now the two big modules go in. Each one carries two "
                    "graphics processors and one ordinary processor, with "
                    "about 17,000 small components by NVIDIA's count. "
                    "Each module makes two joints as it slides home. One "
                    "is electrical, into the midplane, and it carries "
                    "power, data and a health signal all through one "
                    "plug. The other is for cooling liquid, into a rail "
                    "that runs between the two modules. It is a coupling "
                    "that seals itself, so no rubber hose is fitted. (In "
                    "NVIDIA's published design the liquid pipework sits "
                    "with the midplane and not between the modules. The "
                    "kind of joint is the same.) That "
                    "makes five joints so far and still no cables. The "
                    "old-way counter now reads seven cables and four "
                    "hoses."
                ),
                plain=(
                    "The two Vera Rubin superchip modules slide in. Each "
                    "makes an electrical blind mate to the midplane "
                    "(power, data and management in one connector) and a "
                    "fluid blind mate to the coolant rail. The ledger "
                    "holds five mates. Internal cables and hoses are "
                    "still zero. The counterfactual needs three cables "
                    "and two hoses per module here, so it stands at seven "
                    "cables and four hoses."
                ),
                standard=(
                    "The two Vera Rubin superchip modules are seated, "
                    "each carrying two Rubin GPUs and one Vera CPU. Each "
                    "makes two mates in one motion. The electrical mate "
                    "to the midplane carries the module's power, its data "
                    "links to the front bays and its management signal "
                    "through one connector set. The fluid mate joins the "
                    "module's cold plates to the tray's coolant rail "
                    "through a blind-mate coupling, which is what "
                    "'hose-free' means inside the tray. NVIDIA's MGX 1.2 "
                    "specification puts that manifold with the midplane, "
                    "as one assembly, and not between the modules as "
                    "drawn here; the join is a blind-mate quick "
                    "disconnect either way. The ledger now "
                    "holds five internal mates, and the count of cables "
                    "and hoses among them is zero. The counterfactual "
                    "prices the same joins as discrete parts: one cable "
                    "per electrical medium, so three per module, and a "
                    "supply and a return hose per coupling. It has "
                    "reached seven cables and four hoses. The NVLink "
                    "connectors on each module's rear edge are not mated "
                    "yet; they meet the rack's spine when the tray is "
                    "inserted."
                ),
                technical=(
                    "2 superchip modules (2 Rubin GPUs + 1 Vera CPU "
                    "each): per module one electrical blind mate to the "
                    "midplane (power, data, management) and one fluid "
                    "blind mate to the coolant rail (MGX 1.2 puts the "
                    "manifold on the midplane assembly; the rail's "
                    "position is the drawing's). Ledger +4, "
                    "internalMates 5, cables 0, hoses 0. Counterfactual: "
                    "3 cables + 2 hoses per module, now 7 cables, 4 "
                    "hoses. Rear NVLink connectors unmated until insert."
                ),
                expert=(
                    "+4 mates (2 electrical, 2 fluid). Total 5, cables "
                    "0. Counterfactual 7 cables, 4 hoses."
                ),
            ),
            active=SUPERCHIP_IDS + ["midplane", "liquid-rail"],
            elapsed=4 * SEAT_SECONDS,
            cost=2,
        ),
        _state(
            step=4,
            phase="frontbays",
            label="Front bays filled: every module on the midplane",
            description=L(
                novice=(
                    "Eleven modules go into the front of the tray, one "
                    "after another: eight network cards, one card with "
                    "its own processor for network and security chores, "
                    "one storage module and one small management "
                    "computer. Each slides in until it plugs into the "
                    "midplane. That is eleven more joints, sixteen in "
                    "all, and every one was made by pushing a part into "
                    "place. The tray is built. By the model's clock it "
                    "took 300 seconds, the five minutes NVIDIA quotes. "
                    "The old-way counter has reached 38 cables and 4 "
                    "hoses, and its clock reads 100 minutes, the figure "
                    "reported for the previous tray when NVIDIA launched "
                    "this one. NVIDIA itself has said more than an hour "
                    "and a half, two hours, and nearly two hours. "
                    "Both clocks were set up to land on those numbers, "
                    "so they agree with them by design. One more caution: "
                    "NVIDIA's published design has three wide bays at the "
                    "front, not eleven narrow ones, so the real count of "
                    "parts is not this sketch's fifteen. What the model "
                    "adds is the reason: the difference is the cables."
                ),
                plain=(
                    "The eleven front-bay modules are seated: eight "
                    "ConnectX-9 SuperNICs, the BlueField-4 DPU, a storage "
                    "module and a management module. Each blind-mates to "
                    "the midplane. The ledger is complete at 16 internal "
                    "mates, with no cable and no hose among them. "
                    "Assembly time is 15 seats at 20 seconds, 300 "
                    "seconds, matching NVIDIA's five minutes. The "
                    "counterfactual stands at 38 cables and 4 hoses and "
                    "6,000 seconds, matching the roughly 100 minutes "
                    "reported for the GB300 tray at NVIDIA's launch. The "
                    "model was fitted to both figures. Eleven separate "
                    "front modules is the drawing's choice; the published "
                    "MGX 1.2 example tray has three front bays."
                ),
                standard=(
                    "The front bays are filled: eight ConnectX-9 "
                    "SuperNICs and one BlueField-4 DPU, which NVIDIA says "
                    "connect through the midplane, plus the drawing's "
                    "storage and management modules. Eleven single-card "
                    "modules is the drawing's reading and the published "
                    "design does not support it: the example fanless tray "
                    "in NVIDIA's MGX 1.2 specification has three wide "
                    "front bays, and that specification gives the front "
                    "bays blind-mate coolant connections, which this "
                    "ledger does not count. Eleven more mates "
                    "close the internal ledger at 16: fourteen electrical "
                    "mates to the midplane, one per module, and two fluid "
                    "mates to the coolant rail. Internal cables in the "
                    "tray, counted from the joins of those 16 entries, is "
                    "zero. Assembly time is exact arithmetic: 15 parts at "
                    "20 seconds is 300 seconds. The counterfactual ran "
                    "the same ledger with every electrical medium as a "
                    "cable and every coupling as two hoses: 38 cables, 4 "
                    "hoses, and 300 + 38 x 140 + 4 x 95 = 6,000 seconds. "
                    "Those totals match NVIDIA's five minutes and the "
                    "roughly 100 minutes StorageReview reported for a "
                    "GB300 tray from NVIDIA's CES launch because the "
                    "three constants were fitted to them, so the 20-fold "
                    "ratio is NVIDIA's claim restated, not a measurement. "
                    "NVIDIA's own figures for the older tray are 'more "
                    "than 1.5 hours', 'two hours' and 'nearly two hours'. "
                    "The 38 is this model's count for this module list. "
                    "NVIDIA's count for the actual Blackwell tray is 43."
                ),
                technical=(
                    "11 front-bay modules seated (8 ConnectX-9, 1 "
                    "BlueField-4 per NVIDIA; storage and management "
                    "illustrative). Ledger closed: 14 electrical + 2 "
                    "fluid = 16 internal mates; internalCablesInTray 0. "
                    "assemblySeconds = 15 x 20 = 300. Counterfactual: 38 "
                    "cables, 4 hoses, 300 + 38 x 140 + 4 x 95 = 6,000 s. "
                    "Constants fitted to NVIDIA's 5 min and to about 100 "
                    "min (StorageReview, CES 2026); Blackwell tray is 43 "
                    "cables per NVIDIA. MGX 1.2 example tray: 3 front "
                    "bays, liquid-cooled; 11 dry modules is the drawing's."
                ),
                expert=(
                    "+11 mates, ledger closed at 16, cables 0, 300 s. "
                    "Counterfactual 38 cables + 4 hoses, 6,000 s. Fitted."
                ),
            ),
            active=FRONT_BAY_IDS + ["midplane"],
            elapsed=_T_BUILT,
            cost=3,
        ),
        _state(
            step=5,
            phase="test",
            label="Every mate verified",
            description=L(
                novice=(
                    "This is the slowest step, and it is the price of "
                    "building a tray this way. A person who plugs in a "
                    "cable can see it click and give it a tug. A blind "
                    "joint is hidden behind the part that made it, and "
                    "each plug has hundreds of tiny pins. If one pin is "
                    "bent, nobody can see it. So the finished tray goes "
                    "on a test stand. Power is applied, each module is "
                    "asked to answer through the midplane, data is sent "
                    "across every link, and the cooling path is put under "
                    "pressure to check that the two couplings do not "
                    "leak. NVIDIA has not said how its factories test "
                    "these trays or how long it takes. The half hour "
                    "shown here is a guess, and it is left out of the "
                    "five minutes. No part is added in this step, so the "
                    "joint counters do not move."
                ),
                plain=(
                    "The longest stage. A blind mate cannot be inspected "
                    "by eye, so the assembled tray is tested: power "
                    "sequenced through the midplane, every module "
                    "detected over the management path, every data link "
                    "exercised, and the coolant path pressure-tested "
                    "across its two couplings. NVIDIA has not published "
                    "the test procedure or its duration. The 30 minutes "
                    "here is illustrative and is not part of the "
                    "five-minute assembly figure. The ledger does not "
                    "change."
                ),
                standard=(
                    "The longest stage in the trace, and the honest cost "
                    "of a tray with no cables. A cable is a joint a "
                    "person can see, feel and reseat. A blind mate is "
                    "made out of sight, across hundreds of contacts per "
                    "connector, and its alignment depends on tolerances "
                    "in the chassis, the midplane and every module. The "
                    "work that left the assembler's hands went into "
                    "precision and into test. So the assembled tray is "
                    "verified as a unit: power is sequenced through the "
                    "midplane, each of the fourteen modules is detected "
                    "over its management path, every data link is "
                    "trained and exercised, and the coolant path is "
                    "pressure-tested across its two couplings. Sixteen "
                    "mates are checked and none is added. There is a "
                    "second cost the test also guards against. With a "
                    "harness, a bad link can be one cable. Here the "
                    "routing is one board, and a fault in the midplane "
                    "is a fault in the tray. NVIDIA has not published "
                    "how trays are tested or for how long, so the 30 "
                    "minutes shown is illustrative and the content of "
                    "the test is the twin's reading. It is not counted "
                    "in NVIDIA's five minutes, and nothing NVIDIA has "
                    "said suggests it should be."
                ),
                technical=(
                    "Max-dwell stage. Tray verified as a unit: power "
                    "sequencing through the midplane, 14 modules detected "
                    "over management, data links trained and exercised, "
                    "coolant path pressure-tested across 2 couplings. 16 "
                    "mates checked, ledger unchanged, trayTested true. "
                    "Procedure and duration unpublished (30 min "
                    "illustrative, outside the 300 s). Midplane is a "
                    "single point of failure for the tray."
                ),
                expert=(
                    "Max dwell: 16 blind mates proven by test, not by "
                    "eye. Ledger unchanged. Procedure unpublished."
                ),
            ),
            active=IN_TRAY,
            elapsed=_T_TESTED,
            cost=6,
        ),
        _state(
            step=6,
            phase="insert",
            label="Tray pushed into the rack",
            description=L(
                novice=(
                    "The tested tray is slid into the rack, a cabinet "
                    "that holds 18 of them. As it reaches the back, four "
                    "more joints make themselves. The power board clips "
                    "onto a metal bar that carries electricity up the "
                    "rack. Each of the two big modules plugs into the "
                    "spine, the bundle of copper cables at the back that "
                    "links every graphics processor in the rack to every "
                    "other. And the cooling rail couples to the rack's "
                    "pipes. Those spine cables are worth a second look: "
                    "NVIDIA says there are about 5,000 of them. They "
                    "arrive as four ready-made blocks, already tested. "
                    "So this rack is full of cables. They are just not "
                    "inside the tray, and nobody plugs them in one at a "
                    "time."
                ),
                plain=(
                    "The tray slides into the rack and four edge mates "
                    "are made in one motion: the power board onto the "
                    "busbar, each superchip module onto the NVLink "
                    "spine, and the coolant rail onto the rack manifold. "
                    "None of these is inside the tray, so they are "
                    "counted separately. The spine itself holds about "
                    "5,000 copper cables in four preassembled cartridges, "
                    "by NVIDIA's count. The rack has cables; the tray "
                    "does not."
                ),
                standard=(
                    "The tray is pushed into its slot and meets the "
                    "rack. Four edge mates are made in one motion: the "
                    "power entry board clips onto the busbar, the two "
                    "superchip modules mate to the NVLink spine, and the "
                    "coolant rail couples to the rack manifold. The twin "
                    "counts these apart from the tray's 16 internal "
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
                    "Whichever wording is right, "
                    "none of them is inside the tray. Coolant is joined "
                    "here, before the tray carries any load, the order "
                    "DellPowerEdgeXE9712/ dwells on."
                ),
                technical=(
                    "Tray inserted: 4 edge blind mates in one motion "
                    "(busbar, 2 NVLink to the spine, coolant to the "
                    "manifold). edgeMates 4, counted apart from the 16 "
                    "internal. Spine: 4 cartridges, about 5,000 copper "
                    "cables (NVIDIA). Coolant edge per MGX 1.2: UQD "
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
            active=["power-board", "liquid-rail"] + SUPERCHIP_IDS + RACK_SIDE,
            elapsed=_T_INSERTED,
            cost=2,
        ),
        _state(
            step=7,
            phase="fabric",
            label="Network cables plugged at the faceplate",
            description=L(
                novice=(
                    "Now a person does plug in cables, nine of them, and "
                    "the model counts them openly. Each of the eight "
                    "network cards and the processor card has a socket "
                    "on the front of the tray, and a cable from the "
                    "data centre's network plugs into each one. These "
                    "cables connect this rack to other racks, so they "
                    "have to exist. They are on the outside of the "
                    "tray's front panel. The counter for cables on the "
                    "faceplate goes to nine. The counter for cables "
                    "inside the tray stays at zero. Keeping both on "
                    "screen is the honest way to show what 'cable-free' "
                    "does and does not mean."
                ),
                plain=(
                    "Nine scale-out network cables are plugged into the "
                    "faceplate: one per SuperNIC and one for the DPU. "
                    "They are real cables, plugged by hand, and the "
                    "faceplate counter reads nine. They sit outside the "
                    "tray and belong to the rack's network, so internal "
                    "cables in the tray is still zero. One cable per "
                    "module is the drawing's count; a real port layout "
                    "may differ."
                ),
                standard=(
                    "The scale-out network is connected at the "
                    "faceplate: one cable into each of the eight "
                    "ConnectX-9 modules and one into the BlueField-4, "
                    "nine in this drawing. These are cables in every "
                    "sense, routed and plugged by a person, and the "
                    "twin counts them where they are, outside the tray, "
                    "on a counter that is not zero. They join this rack "
                    "to others over Ethernet or InfiniBand, the fabric "
                    "that DellPowerSwitchSN6000/ and DellQuantumX800/ "
                    "model, and they stay with the rack when a tray is "
                    "withdrawn. One cable per module is the drawing's "
                    "stand-in; NVIDIA's port counts per module were not "
                    "taken from a specification. The internal ledger is "
                    "untouched at 16 mates and no cables."
                ),
                technical=(
                    "9 faceplate cables plugged (8 ConnectX-9, 1 "
                    "BlueField-4; one per module is the drawing's "
                    "count). faceplateCables 9, external to the tray. "
                    "internalCablesInTray 0, internalMates 16."
                ),
                expert=(
                    "+9 faceplate cables, external. Internal cables 0."
                ),
            ),
            active=NIC_IDS + ["dpu", "fabric"],
            elapsed=_T_CABLED,
            cost=2,
        ),
        _state(
            step=8,
            phase="run",
            label="Running: no cable inside the tray",
            description=L(
                novice=(
                    "The tray is working. Read the counters together. "
                    "Inside the tray there are sixteen joints, and the "
                    "number of cables among them is zero. The model did "
                    "not just write that zero down: it went through the "
                    "list of joints and counted how many are cables. Run "
                    "the same count on the same parts wired the old way "
                    "and it gives 38 cables and 4 hoses. At the back, "
                    "four joints connect the tray to the rack. At the "
                    "front, nine network cables are plugged in. NVIDIA's "
                    "claim is that a tray like this is put together in "
                    "five minutes where the last one took nearly two "
                    "hours. The model cannot prove that. It can show "
                    "where such a difference would come from: 38 fewer "
                    "things to route, plug and get wrong."
                ),
                plain=(
                    "The tray is in service. The internal ledger reads "
                    "16 mates and zero cables, counted from the joins. "
                    "The same ledger under the cabled design reads 38 "
                    "cables and 4 hoses. At the edge are four rack "
                    "mates and nine faceplate cables. Assembly took 300 "
                    "seconds in the model against 6,000 for the "
                    "counterfactual, both fitted to NVIDIA's published "
                    "figures. The zero is a statement about the tray, "
                    "not the rack."
                ),
                standard=(
                    "The tray is carrying load, and the ledger is the "
                    "result. Sixteen internal mates are in place, "
                    "fourteen electrical and two fluid, and the count "
                    "of cables among them is zero, as it has been on "
                    "every step. The number is derived: the engine sums "
                    "the cables each mated join needs under the "
                    "midplane design, and the same function under the "
                    "cabled design returns 38 cables and 4 hoses for "
                    "the same modules. Around the tray the picture is "
                    "complete and not cable-free: four blind mates to "
                    "the rack, nine network cables on the faceplate, "
                    "and about 5,000 copper cables in the spine behind. "
                    "NVIDIA's claims are that the tray is 'cable-free, "
                    "hose-free, and fanless', and that assembly fell "
                    "from nearly two hours to five minutes, 'up to 20x "
                    "faster'. In January 2026 NVIDIA wrote 'up to 18x' "
                    "and 'more than 1.5 hours', Jensen Huang said two "
                    "hours, and StorageReview reported about 100 "
                    "minutes. In July 2026 an NVIDIA blog post said "
                    "'from hours to one minute'. The model's 300 and "
                    "6,000 seconds were fitted to five minutes and 100 "
                    "minutes and prove nothing about any of them. What "
                    "the model "
                    "contributes is the mechanism: in the time ledger, "
                    "every second of the difference is a cable or a "
                    "hose."
                ),
                technical=(
                    "In service. Internal: 16 mates (14 electrical, 2 "
                    "fluid), internalCablesInTray 0, counted. Same "
                    "ledger, cabled design: 38 cables, 4 hoses. Edge: 4 "
                    "rack mates, 9 faceplate cables; spine about 5,000 "
                    "cables. assemblySeconds 300 vs 6,000 (fitted to "
                    "NVIDIA's 5 min and StorageReview's about 100 min; "
                    "NVIDIA says >1.5 h and 18x, two hours, nearly two "
                    "hours and 'up to 20x', and once 'one minute')."
                ),
                expert=(
                    "Serving. 16 mates, 0 internal cables (ledgered); "
                    "counterfactual 38 + 4 hoses. Edge 4 mates, 9 "
                    "cables. 300 s vs 6,000 s, fitted."
                ),
            ),
            active=EVERYTHING,
            elapsed=_T_RUNNING,
            cost=2,
        ),
        _state(
            step=9,
            phase="fault",
            label="One SuperNIC reports errors",
            description=L(
                novice=(
                    "Three months later, in this made-up story, one of "
                    "the eight network cards starts making errors. The "
                    "tray's small management computer notices, because "
                    "the midplane carries a health signal from every "
                    "module, and it names the card: the third one. The "
                    "operators move the tray's work elsewhere, because "
                    "NVIDIA says a compute tray has to be taken "
                    "offline for maintenance. Nothing has "
                    "been unplugged yet, so every joint counter is "
                    "unchanged. The ninety days and the failed card are "
                    "invented for the example. NVIDIA has published no "
                    "failure rates for these modules."
                ),
                plain=(
                    "After 90 illustrative days, the third ConnectX-9 "
                    "module reports link errors. The management module "
                    "identifies the slot over the midplane's management "
                    "path, and the tray's workload is drained, since "
                    "NVIDIA says a compute tray must be offline for "
                    "maintenance. No join "
                    "has been touched, so the ledger is unchanged. The "
                    "fault and its timing are a scenario; no failure "
                    "data for these modules is published."
                ),
                standard=(
                    "The service half of the trace begins with a "
                    "scenario: after 90 days, the third ConnectX-9 "
                    "module starts reporting link errors. The "
                    "management module reads each slot's health over "
                    "the midplane's management path and names the "
                    "module, and the operators drain the tray's "
                    "workload. The ledger has not moved: 16 internal "
                    "mates, four rack mates, nine faceplate cables. "
                    "NVIDIA describes health checks on Rubin GPUs that "
                    "do not disturb running work and NVLink switch "
                    "trays that can be replaced while the rack runs. For "
                    "the compute tray its January 2026 developer blog is "
                    "explicit: 'the compute tray must be taken offline "
                    "during maintenance'. The trace follows that and "
                    "stops the tray's work first. The fault, the "
                    "module chosen and the 90 days are invented for the "
                    "example."
                ),
                technical=(
                    "Scenario: nic-3 reports link errors at t = 90 days "
                    "(illustrative). Slot identified over the "
                    "midplane's management path; workload drained, "
                    "trayServing false. Ledger unchanged (16 internal, "
                    "4 edge, 9 faceplate). NVIDIA: 'the compute tray "
                    "must be taken offline during maintenance'; the "
                    "trace drains first."
                ),
                expert=(
                    "nic-3 faults (scenario). Drained. Ledger "
                    "unchanged."
                ),
            ),
            active=[SERVICED, "bmc", "midplane"],
            elapsed=_T_FAULT,
            cost=2,
        ),
        _state(
            step=10,
            phase="service",
            label="Failed module pulled",
            description=L(
                novice=(
                    "A technician unplugs the one network cable on the "
                    "front of the bad card, then pulls the card straight "
                    "out of its bay. Its plug leaves the midplane as it "
                    "goes. One joint inside the tray is undone, so the "
                    "count drops from sixteen to fifteen, and the cables "
                    "on the front drop from nine to eight. The tray "
                    "stays in the rack with its lid on. In the model "
                    "this takes twenty seconds. In the old-way version, "
                    "the same card would have three cables to trace and "
                    "unplug inside the tray, and the model's clock for "
                    "that reads over seven minutes. NVIDIA has given no "
                    "time for swapping a single module, so both figures "
                    "come from this model's own arithmetic."
                ),
                plain=(
                    "The technician unplugs the module's faceplate "
                    "cable and withdraws the module from its bay. One "
                    "internal mate is broken: the ledger reads 15 mates "
                    "and eight faceplate cables. The model charges one "
                    "seat time, 20 seconds. The counterfactual must "
                    "also undo the module's three internal cables: 20 + "
                    "3 x 140 = 440 seconds. NVIDIA has not published a "
                    "per-module service time; these come from the "
                    "fitted constants. That the tray stays in the rack "
                    "for a front-bay swap, and that one card is its own "
                    "module, are the twin's reading."
                ),
                standard=(
                    "The failed module comes out. Its faceplate cable "
                    "is unplugged and left hanging in the rack, and the "
                    "module is withdrawn from its bay, which breaks "
                    "exactly one internal join: its blind mate to the "
                    "midplane. The ledger reads 15 internal mates and "
                    "eight faceplate cables. No other module is "
                    "touched, because no other module shares a "
                    "connector with it. The time is the seat model run "
                    "backwards: one pull, 20 seconds. The "
                    "counterfactual has to disturb three cables to free "
                    "the same module, and by the same constants takes "
                    "20 + 3 x 140 = 440 seconds, before counting the "
                    "time to slide the tray out and open it, which the "
                    "model leaves out. NVIDIA claims faster "
                    "serviceability in the same breath as faster "
                    "assembly ('up to 20x faster assembly and "
                    "serviceability', and earlier 'reduces service time "
                    "by up to 18x') but gives no per-module time, so "
                    "these seconds are the twin's arithmetic from "
                    "fitted constants. That the tray stays in the rack "
                    "while a front-bay module is changed is the twin's "
                    "reading of NVIDIA's 'front modular bays'. So is "
                    "the idea that one SuperNIC is a module on its own: "
                    "the published MGX 1.2 example tray has three wide "
                    "front bays, so a real swap probably moves a bay "
                    "holding several cards."
                ),
                technical=(
                    "nic-3 withdrawn: faceplate cable unplugged, 1 "
                    "internal blind mate broken. internalMates 15, "
                    "faceplateCables 8, matesDisturbed 1. "
                    "serviceSeconds 20 (one pull). Counterfactual: 3 "
                    "cables disturbed, 20 + 3 x 140 = 440 s, tray "
                    "access time unmodelled. Per-module times "
                    "unpublished; tray staying racked and one NIC per "
                    "module are the twin's reading (MGX 1.2 example: 3 "
                    "front bays)."
                ),
                expert=(
                    "nic-3 out: 15 mates, 8 faceplate cables, 20 s. "
                    "Counterfactual 3 cables, 440 s."
                ),
            ),
            active=[SERVICED, "fabric"],
            elapsed=_T_PULLED,
            cost=2,
        ),
        _state(
            step=11,
            phase="returned",
            label="Replaced and back in service",
            description=L(
                novice=(
                    "A new card slides into the empty bay until it plugs "
                    "into the midplane, and the network cable goes back "
                    "into its front. The count of joints inside the tray "
                    "is sixteen again. The tray checks the new card and "
                    "returns to work. The whole swap took forty seconds "
                    "of hands-on time in the model, and it touched one "
                    "joint inside the tray. The old-way version would "
                    "have taken nearly fifteen minutes and touched three "
                    "cables. Through the whole story, from loose parts "
                    "to repair, the counter for cables inside the tray "
                    "never left zero. There is a limit worth knowing: "
                    "if the midplane itself failed, no quick swap would "
                    "fix it, because every other part plugs into it."
                ),
                plain=(
                    "The replacement module is seated and blind-mates "
                    "to the midplane; its faceplate cable is plugged "
                    "back. The ledger is back to 16 internal mates and "
                    "nine faceplate cables, with 17 mating actions in "
                    "total. Hands-on service time is two seat times, 40 "
                    "seconds, against 880 seconds for the "
                    "counterfactual. One mate was disturbed against "
                    "three cables. Internal cables in the tray is zero, "
                    "as on every step. A midplane fault would not be "
                    "this cheap."
                ),
                standard=(
                    "The replacement ConnectX-9 slides into the bay and "
                    "blind-mates to the midplane, the faceplate cable "
                    "is plugged back, the management module detects the "
                    "new part, and the tray returns to service. The "
                    "ledger is whole again: 16 internal mates in place, "
                    "17 mating actions over the tray's life so far, "
                    "nine faceplate cables. The service cost one pull "
                    "and one seat, 40 seconds of hands-on time, and "
                    "disturbed one internal join. The counterfactual "
                    "disturbed three cables twice over and took 2 x (20 "
                    "+ 3 x 140) = 880 seconds, 22 times as long by "
                    "these fitted constants. Internal cables in the "
                    "tray reads zero, as it has on all twelve steps. "
                    "The trade should be stated plainly. Replacing a "
                    "module is cheap because each module's wiring ends "
                    "at its own connector. Replacing the midplane is "
                    "the opposite case: every module must come out "
                    "first, and the twin does not model it. The modular "
                    "idea is the one DellPowerEdgeR770/ shows on a "
                    "standard server."
                ),
                technical=(
                    "Replacement seated: internalMates 16, "
                    "matesMadeTotal 17, faceplateCables 9, trayServing "
                    "true. serviceSeconds 2 x 20 = 40, matesDisturbed "
                    "1. Counterfactual 2 x (20 + 3 x 140) = 880 s, 3 "
                    "cables disturbed. internalCablesInTray 0 on all 12 "
                    "steps. Midplane replacement unmodelled."
                ),
                expert=(
                    "Swap done: 40 s, 1 mate disturbed; counterfactual "
                    "880 s, 3 cables. Internal cables 0 throughout."
                ),
            ),
            active=EVERYTHING,
            elapsed=_T_RETURNED,
            cost=2,
        ),
    ]


# Sanity at import: the schedule seats every part exactly once.
assert sorted(p for parts in SEATS.values() for p in parts) == sorted(["midplane"] + MODULE_IDS)
assert len(CONNECTIONS) == len(INTERNAL) + len(RACK_MATES) + len(FACEPLATE)
