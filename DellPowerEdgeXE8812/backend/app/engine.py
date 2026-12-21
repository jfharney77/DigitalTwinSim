"""Pure rack bring-up engine for the PowerEdge XE8812.

``simulate()`` returns the deterministic trace of a fanless Vera Rubin NVL4
rack from dry and dark to steady full load. Same purity rule as every other
twin in this repo: no FastAPI, no IO, no timers, no randomness. The frontend
owns the playback clock, and each ``PowerOnState`` is plain data the
renderer consumes. ``cycle_cost`` marks the long stage (per-branch leak and
flow verification) so the UI dwells on it.

The one idea is an absence. There are no fans, so the heat ledger has one
exit: ``liquid_watts`` is the sum of the heat delivered to the cold-plate
branches, ``air_watts`` is zero, and the two together equal ``it_watts``
exactly on every step. The engine builds the electrical load from a
per-board component budget and routes each component's heat to the branch
its kind sits on; nothing is ever routed to air because no region of the
map can carry it. Wattages, flows and timings are illustrative, chosen to
land at Dell's "more than 300 kW" rack figure; favor a correct mental model
over measured numbers (project scope guardrail).

That ledger is drawn around the compute trays. A second one, drawn around the
whole rack, is in ``room.py``: the power shelves' conversion loss, the
busbar's resistance and the warm outer surfaces do put some heat into the
room, and each step carries that as a range (``room_watts_low`` to
``room_watts_high``) beside ``facility_watts``. It changes nothing above:
``air_watts`` is the trays' and stays zero.
"""

from __future__ import annotations

from twinkit import fluids

from . import room
from .anatomy import BOARDS, BOARDS_PER_RACK, GPUS_PER_BOARD, board_regions
from .leveling import L
from .models import PowerOnState

#: The coolant is of the PG25 class. Its properties are read from the shared
#: table: Dow's typical properties for DOWFROST at 30 % propylene glycol by
#: volume (``twinkit.fluids.DOWFROST_30V``), the nearest table to PG25 that
#: was opened. Neither Dell nor the table says what PG25 itself measures.
COOLANT_FLUID = fluids.DOWFROST_30V
#: Temperature the properties are read at. Illustrative: a mid-loop coolant
#: temperature, and a printed row of the table (so nothing is interpolated).
COOLANT_DESIGN_TEMP_C = 40.0
COOLANT_CP_J_PER_KG_K = fluids.cp(COOLANT_FLUID, COOLANT_DESIGN_TEMP_C) * 1000.0
COOLANT_DENSITY_KG_PER_L = fluids.rho(COOLANT_FLUID, COOLANT_DESIGN_TEMP_C) / 1000.0
DESIGN_FLOW_LPM = 450

#: The plant that runs before anything is powered, and never stops.
PLANT = ["cdu", "facility-water", "supply-manifold", "return-manifold"]


def _per_board(kind: str) -> list[str]:
    """Region ids of one kind on every drawn board (lockstep by construction)."""
    prefix = {"gpu": "gpu", "cpu": "cpu-", "nvlink": "nvlink-", "nic": "nic-",
              "sensor": "sensor-", "branch": "branch-"}[kind]
    return [rid for b in BOARDS for rid in board_regions(b) if rid.startswith(prefix)]


BRANCHES = _per_board("branch")
SENSORS = _per_board("sensor")
CPUS = _per_board("cpu")
GPUS = _per_board("gpu")
NVLINKS = _per_board("nvlink")
NICS = _per_board("nic")


def heat_ledger(
    per_board: dict[str, int], boards: int = BOARDS_PER_RACK
) -> tuple[int, int, int]:
    """(it_watts, liquid_watts, air_watts) for one rack.

    ``per_board`` is one NVL4 board's electrical budget by component. The
    electrical load is that budget times the boards drawing it (the rack's 36,
    or 35 with one board out in ``scenarios.py``). Heat is routed
    by where each component sits: every heat-producing kind sits on its
    board's cold-plate branch (pinned in tests/test_anatomy.py), so all of
    it goes to liquid. The air term is the heat of components with no
    branch under them, and there are none."""
    on_branch = {"standby", "cpu", "gpu", "nic"}
    it = sum(per_board.values()) * boards
    liquid = sum(w for k, w in per_board.items() if k in on_branch) * boards
    air = sum(w for k, w in per_board.items() if k not in on_branch) * boards
    return it, liquid, air


def coolant_rise_c(it_watts: int, flow_lpm: int) -> float:
    """Return-minus-supply temperature: Q = m_dot * cp * dT, solved for dT."""
    if flow_lpm == 0:
        return 0.0
    m_dot = flow_lpm / 60.0 * COOLANT_DENSITY_KG_PER_L
    return round(it_watts / (m_dot * COOLANT_CP_J_PER_KG_K), 1)


def room_fields(
    it_watts: int, flow_lpm: int, rise_c: float, shelf_cooling: str = "unknown"
) -> dict[str, int]:
    """The rack-boundary figures one step carries, in whole watts.

    ``shelf_cooling`` is "air", "liquid" or "unknown". Dell has not published
    which, so the default is "unknown" and the range spans both. The surface
    term is computed at the step's own ``coolant_rise_c`` and is not taken
    back out of it: at full load it is under 0.4 % of the heat in the coolant
    and does not move the rise's one decimal (spec_room.md, Lemma 4)."""
    ledger = room.room_ledger(
        it_watts, flow_lpm, rise_c,
        shelf=room.DEFAULT_SHELF._replace(cooling=shelf_cooling),
    )
    return {
        "room_watts_low": round(ledger.room_watts_low),
        "room_watts_high": round(ledger.room_watts_high),
        "facility_watts": round(ledger.facility_watts),
    }


def _state(
    *,
    step: int,
    phase: str,
    label: str,
    description: str,
    active: list[str],
    per_board: dict[str, int],
    flow_lpm: int,
    elapsed: int,
    cost: int = 1,
    fused: bool = False,
    fabric: bool = False,
    boards: int = BOARDS_PER_RACK,
) -> PowerOnState:
    it, liquid, air = heat_ledger(per_board, boards)
    rise = coolant_rise_c(it, flow_lpm)
    return PowerOnState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active,
        it_watts=it,
        liquid_watts=liquid,
        air_watts=air,
        fans_installed=0,
        flow_lpm=flow_lpm,
        coolant_rise_c=rise,
        **room_fields(it, flow_lpm, rise),
        gpus_in_domain=GPUS_PER_BOARD if fused else 0,
        domains_fused=boards if fused else 0,
        fabric_up=fabric,
        elapsed_seconds=elapsed,
        cycle_cost=cost,
    )


# Illustrative per-board budgets (watts, one NVL4 board: 4 Rubin, 2 Vera,
# SuperNICs, and the tray's standby electronics). Times 36 boards per rack.
_STANDBY = {"standby": 80}
_BOOTED = {"standby": 80, "cpu": 900}
_GPUS_UP = {"standby": 80, "cpu": 900, "gpu": 3000}
_FUSED = {"standby": 80, "cpu": 900, "gpu": 3200}
_FABRIC = {"standby": 80, "cpu": 900, "gpu": 3200, "nic": 300}
_FULL = {"standby": 80, "cpu": 1100, "gpu": 6800, "nic": 350}

_EVERYTHING_BUT_PLANT = (
    ["power-shelves", "rack-mgmt"] + CPUS + GPUS + NVLINKS + NICS + SENSORS + BRANCHES
)


def simulate(shelf_cooling: str = "unknown") -> list[PowerOnState]:
    """The rack's journey from dry and dark to steady full load, as pure data.

    ``shelf_cooling`` says how the power shelves are cooled, which only the
    room figures read: "unknown" (the default, and what is published) gives
    the range across both answers, "air" and "liquid" narrow it."""
    if shelf_cooling not in room.SHELF_COOLING:
        raise ValueError(f"unknown shelf cooling {shelf_cooling!r}")
    trace = _bring_up()
    if shelf_cooling == "unknown":
        return trace
    return [
        s.model_copy(update=room_fields(s.it_watts, s.flow_lpm, s.coolant_rise_c, shelf_cooling))
        for s in trace
    ]


def _bring_up() -> list[PowerOnState]:
    return [
        _state(
            step=0,
            phase="off",
            label="Racked and plumbed, dry and dark",
            description=L(
                novice=(
                    "The rack stands in the data hall, switched off and empty "
                    "of liquid. It has been connected to two things: "
                    "electricity, and the building's water pipes. Look for the "
                    "fans and you will not find any. In most computers the "
                    "fans are the cooling. Here the cooling is a set of pipes "
                    "and metal plates, and until those pipes are full there is "
                    "no cooling at all, which is why nothing can be switched on "
                    "yet. Dell announced this machine in June 2026 and says it "
                    "will be available in early 2027, so everything you see is "
                    "a model of how it is designed to work, not a recording of "
                    "a real one."
                ),
                plain=(
                    "The rack is installed, wired to power and plumbed to the "
                    "building's water, but dry and dark. There are no fans in "
                    "its compute trays, so its only cooling is the liquid "
                    "loop, and an empty loop means no cooling at all. That "
                    "sets the order of everything that follows: liquid first, "
                    "then power. Dell announced the XE8812 in June 2026 with "
                    "availability in early 2027; this trace models the "
                    "design, not a measured machine."
                ),
                standard=(
                    "The XE8812 rack stands installed, cabled to power and "
                    "plumbed to facility water, dry and dark. There is no fan "
                    "anywhere in its compute trays: Dell describes the "
                    "platform as fanless and 100% direct liquid-cooled, CPUs "
                    "and GPUs alike. That changes what bring-up means. In an "
                    "air-cooled server, cooling spins up alongside the chips; "
                    "here there is no fallback path for heat, so an empty "
                    "loop is not reduced cooling, it is none, and liquid must "
                    "come first. The product was announced on June 22, 2026 "
                    "and Dell says it will be globally available in early "
                    "2027, so this trace models the design; its wattages and "
                    "timings are illustrative."
                ),
                technical=(
                    "Installed, power and facility water connected, loop "
                    "dry. Fanless trays: no air path exists, so cooling is a "
                    "precondition for power, not a concurrent ramp. Announced "
                    "2026-06-22, GA early 2027 (Dell); values illustrative."
                ),
                expert=(
                    "Dry, dark, fanless. No air path; liquid gates power. "
                    "Announced, not shipping; illustrative values."
                ),
            ),
            active=[],
            per_board={},
            flow_lpm=0,
            elapsed=0,
        ),
        _state(
            step=1,
            phase="fill",
            label="The loop fills and the pumps start",
            description=L(
                novice=(
                    "The first thing that happens is plumbing. Coolant, a mix "
                    "of water and antifreeze, flows in from the coolant plant "
                    "at the bottom of the rack. It rises up the pipe on the "
                    "left, runs along the channel under each board, and comes "
                    "back down the pipe on the right. Air bubbles are bled out, "
                    "because a bubble stuck in a cooling plate is a hot spot "
                    "waiting to happen. Then the pumps start and the liquid "
                    "begins to circulate slowly. Not a single chip has power "
                    "yet: the liquid has to be moving before anything is "
                    "allowed to make heat."
                ),
                plain=(
                    "The coolant distribution unit (CDU) at the bottom of the "
                    "rack fills the loop: up the supply manifold on the left, "
                    "through the cold-plate branch under each board, back down "
                    "the return manifold on the right. Air is bled out, "
                    "because trapped air in a cold plate blocks heat transfer, "
                    "and the pumps start at a low rate. No chip is powered "
                    "yet; the liquid moves before anything makes heat."
                ),
                standard=(
                    "The coolant distribution unit (CDU: pumps plus a "
                    "liquid-to-liquid heat exchanger that hands the heat to "
                    "facility water) fills the rack's loop. Coolant rises the "
                    "supply manifold on the left, runs through the cold-plate "
                    "branch under every board in parallel, and returns down "
                    "the right-hand manifold. The loop is degassed, since "
                    "trapped air in a cold plate insulates exactly where heat "
                    "must cross, and the pumps start at a priming rate. Flow "
                    "is now above zero and the electrical load is still zero: "
                    "in a rack with no fans, liquid strictly precedes the "
                    "first watt, and the tests pin that order."
                ),
                technical=(
                    "CDU fills the secondary loop: supply manifold, parallel "
                    "cold-plate branches, return manifold; degas; pumps at "
                    "priming flow. flowLpm > 0 while itWatts == 0, asserted "
                    "as flow-before-first-watt."
                ),
                expert=(
                    "Fill, degas, pumps at priming flow. Flow > 0, IT = 0. "
                    "Flow precedes the first watt."
                ),
            ),
            active=PLANT + BRANCHES,
            per_board={},
            flow_lpm=120,
            elapsed=600,
            cost=2,
        ),
        _state(
            step=2,
            phase="verify",
            label="Every branch checked for leaks and flow",
            description=L(
                novice=(
                    "This is the slowest step of the whole start-up, and it is "
                    "all about safety. The pumps come up to full speed, and "
                    "sensors on every branch check two things: that no liquid "
                    "is leaking anywhere, especially at the couplings where "
                    "each tray plugs into the pipes, and that liquid is "
                    "flowing fast enough under every board. A board is only "
                    "allowed to switch on if its own branch passes. Why so "
                    "careful? Because there is no backup. An ordinary computer "
                    "whose cooling falters still has air around it. A board "
                    "in this rack with no flow under it has nothing at all, "
                    "and a modern graphics chip would overheat within seconds."
                ),
                plain=(
                    "The longest stage. The pumps ramp to design flow and "
                    "each branch is verified on its own: pressure holds (no "
                    "leaks, above all at the quick disconnects where trays "
                    "couple to the manifolds), and flow through the branch "
                    "reaches what its cold plates need. A board is released "
                    "for power only when its branch passes. The caution is "
                    "the price of having no fans: a board with no flow has "
                    "no other way to shed heat, and at these power densities "
                    "a GPU would overheat in seconds."
                ),
                standard=(
                    "The longest stage in the trace, and the honest cost of a "
                    "fanless design. The pumps ramp to design flow and every "
                    "cold-plate branch is verified on its own: a pressure "
                    "hold proves there are no leaks, especially at the "
                    "dry-break quick disconnects where each tray couples to "
                    "the manifolds, and the branch's flow sensor must read "
                    "the rate its cold plates need. A board may be powered "
                    "only once its branch passes. In an air-cooled server a "
                    "weak cooling path degrades gracefully, because air is "
                    "still moving past the chips; here a branch without flow "
                    "leaves its board with no heat path at all. Dell has not "
                    "published the XE8812's commissioning sequence; this is "
                    "the twin's model of it, the same verify stage the "
                    "IR7000 twin dwells on."
                ),
                technical=(
                    "Max-dwell stage. Pumps to design flow (~450 L/min, "
                    "illustrative); per-branch pressure-decay leak test "
                    "(quick disconnects first) and flow verification against "
                    "cold-plate minimums. Power release is per branch. "
                    "Commissioning sequence modeled, not published by Dell."
                ),
                expert=(
                    "Max dwell: per-branch leak + flow verify at design flow. "
                    "Power release gated per branch. Modeled sequence."
                ),
            ),
            active=PLANT + BRANCHES + SENSORS,
            per_board={},
            flow_lpm=DESIGN_FLOW_LPM,
            elapsed=1500,
            cost=6,
        ),
        _state(
            step=3,
            phase="power",
            label=L(
                standard="Busbar energizes — management wakes on standby",
                novice="Power arrives — the management computers wake first",
            ),
            description=L(
                novice=(
                    "Now, and only now, electricity reaches the trays. The "
                    "power shelves at the top of the rack switch on and feed a "
                    "thick metal bar, the busbar, that carries power down to "
                    "every tray. On a small trickle of standby power the "
                    "management computers wake: one for the rack and a small "
                    "one on every tray, called the iDRAC, whose job is to look "
                    "after the big chips. Even this trickle makes a little "
                    "heat, and look where it goes: the liquid-heat counter "
                    "rises by exactly as much as the power counter, and the "
                    "air-heat counter stays at zero."
                ),
                plain=(
                    "With every branch verified, the power shelves energize "
                    "and the busbar carries standby power to the trays. The "
                    "rack manager and each tray's iDRAC (the always-on "
                    "management controller) wake, inventory the hardware, and "
                    "start watching the flow and leak sensors. Even this few "
                    "kilowatts of standby load lands in the coolant: liquid "
                    "heat equals electrical load, and air heat stays zero."
                ),
                standard=(
                    "With every branch verified, the power shelves energize "
                    "the busbar and standby power reaches the trays. The rack "
                    "manager and every tray's iDRAC (integrated Dell Remote "
                    "Access Controller: the small always-on computer that "
                    "supervises a server; this repo has a whole twin about "
                    "it) wake, inventory the hardware, and take over watching "
                    "the leak and flow sensors, with a strict policy: no "
                    "verified flow on a branch, no power to its board. The "
                    "first few kilowatts of load appear, and so does the "
                    "ledger that defines this rack: every one of those watts "
                    "arrives in the coolant, and the air term reads zero."
                ),
                technical=(
                    "Busbar energized; standby rails up; rack manager and "
                    "tray iDRACs boot, inventory, and take over sensor "
                    "watch with flow-gated power release. ~3 kW standby "
                    "(illustrative). liquidWatts == itWatts, airWatts == 0."
                ),
                expert=(
                    "Busbar up, standby ~3 kW, iDRACs watching flow. "
                    "Liquid = IT, air = 0."
                ),
            ),
            active=PLANT + BRANCHES + ["power-shelves", "rack-mgmt"],
            per_board=_STANDBY,
            flow_lpm=DESIGN_FLOW_LPM,
            elapsed=1560,
        ),
        _state(
            step=4,
            phase="boot",
            label="The Vera CPUs boot on every board",
            description=L(
                novice=(
                    "The main processors start. Each board carries two of "
                    "NVIDIA's Vera processors, each with 88 cores (a core is "
                    "one independent calculating unit), which is where Dell's "
                    "figure of 176 cores per board comes from. They run their "
                    "start-up checks, tune their memory, and take a roll call "
                    "of the devices around them. The four graphics chips on "
                    "each board are still asleep. Every board starts at the "
                    "same moment, and the heat from 72 processors goes, all "
                    "of it, into the liquid under them."
                ),
                plain=(
                    "Each board's two Vera CPUs (NVIDIA's 88-core Arm "
                    "processors; two per board is Dell's 176 cores, up from "
                    "144 on the Grace-based generation) boot: firmware, memory "
                    "training on their LPDDR5X modules, device enumeration. "
                    "All 36 boards boot together. The GPUs are still dark, "
                    "and the CPUs' heat, like everything else's, goes straight "
                    "into the branch under them."
                ),
                standard=(
                    "On every board, the two Vera CPUs boot. NVIDIA "
                    "specifies Vera at 88 custom Olympus cores, so a board's "
                    "pair is the 176 cores Dell quotes, up from 144 on the "
                    "prior generation's Grace CPUs. Firmware runs, the "
                    "LPDDR5X memory on SOCAMM modules trains, and the devices "
                    "are enumerated; the CPUs will reach their GPUs over "
                    "NVLink-C2C, NVIDIA's coherent chip-to-chip link. All 36 "
                    "boards boot in lockstep, and roughly 36 kW of load "
                    "(illustrative) appears, every watt of it in the coolant, "
                    "because the CPUs sit on the same cold-plate branch as "
                    "the GPUs they feed."
                ),
                technical=(
                    "2× Vera per board (88 Olympus cores each; 176/board vs "
                    "144 on Grace) boot: firmware, LPDDR5X/SOCAMM training, "
                    "enumeration; NVLink-C2C to the GPUs. 36 boards in "
                    "lockstep, ~36 kW (illustrative), all to liquid."
                ),
                expert=(
                    "72 Vera boot in lockstep, ~36 kW. CPUs cold-plated; "
                    "liquid = IT."
                ),
            ),
            active=PLANT + BRANCHES + ["power-shelves", "rack-mgmt"] + CPUS,
            per_board=_BOOTED,
            flow_lpm=DESIGN_FLOW_LPM,
            elapsed=1740,
            cost=2,
        ),
        _state(
            step=5,
            phase="gpuinit",
            label="144 Rubin GPUs wake and train their HBM4",
            description=L(
                novice=(
                    "The graphics chips wake: four on each board, 144 in the "
                    "rack. Each one loads its own software and tunes the "
                    "connection to its stacked memory, a special fast memory "
                    "called HBM4 that sits right beside the chip. The power "
                    "drawn by the rack roughly quadruples in this step. In an "
                    "ordinary server this is when the fans would roar. Here "
                    "nothing gets louder: the pumps were already running at "
                    "full flow, and the only thing that changes is that the "
                    "liquid leaving the rack comes out warmer."
                ),
                plain=(
                    "The 144 Rubin GPUs, four per board, come out of reset "
                    "and train their HBM4 (high-bandwidth memory stacked on "
                    "the package; NVIDIA quotes up to 288 GB per GPU). Load "
                    "roughly quadruples. In an air-cooled server this is "
                    "where the fans ramp; here nothing spins up, because "
                    "the pumps were already at design flow. What changes is "
                    "the coolant's temperature rise across the rack."
                ),
                standard=(
                    "The 144 Rubin GPUs, four on every board, come out of "
                    "reset: firmware loads, then each GPU trains its "
                    "interface to its HBM4 stacks (NVIDIA quotes up to 288 "
                    "GB per Rubin GPU). The load roughly quadruples, to about "
                    "144 kW in this illustrative trace. This is the moment "
                    "an air-cooled server's fan wall roars (the XE9680 twin "
                    "lights its fans here and never lets them go dark). "
                    "Nothing in this rack gets louder. The pumps were already "
                    "at design flow before the first watt; what rises is the "
                    "coolant's temperature across the rack, and the "
                    "liquid-heat counter tracks the load one-for-one. The "
                    "GPUs are awake, and still individuals."
                ),
                technical=(
                    "144× Rubin out of reset; per-stack HBM4 training (up to "
                    "288 GB/GPU). Load ~36 to ~144 kW (illustrative). No "
                    "fan ramp exists; flow is already at design, so the "
                    "response is coolant ΔT, not airflow. Unfused."
                ),
                expert=(
                    "144 Rubin up, HBM4 trains, ~144 kW. No fan ramp: "
                    "ΔT rises at fixed flow. Unfused."
                ),
            ),
            active=PLANT + BRANCHES + ["power-shelves", "rack-mgmt"] + CPUS + GPUS,
            per_board=_GPUS_UP,
            flow_lpm=DESIGN_FLOW_LPM,
            elapsed=1980,
            cost=4,
        ),
        _state(
            step=6,
            phase="fuse",
            label="Each board fuses four GPUs — 36 NVL4 domains",
            description=L(
                novice=(
                    "On each board, the four graphics chips are now joined by "
                    "NVIDIA's fast private wiring, called NVLink, into one "
                    "group that can share memory directly. The counter jumps "
                    "from zero to four in a single step, and four is where it "
                    "stops. That is on purpose. Another Dell rack in this "
                    "repository joins 72 chips into one enormous group, which "
                    "suits training a single giant AI model. This rack is "
                    "built mainly for science, where programs are usually "
                    "written to split their work across many separate "
                    "computers that talk over a network. For that kind of "
                    "work, many small groups with a fast network between them "
                    "is the better buy. So the rack now holds 36 separate "
                    "four-chip groups, not one big one."
                ),
                plain=(
                    "Each board's NVLink joins its four Rubin GPUs into one "
                    "domain that shares memory at NVLink speed. The counter "
                    "snaps from 0 to 4 at once and stops at 4: the rack now "
                    "holds 36 separate NVL4 domains (144 ÷ 4), not one. That "
                    "is the design choice. The XE9712 twin's rack fuses 72 "
                    "GPUs into one domain for giant AI models; HPC codes "
                    "(simulation, genomics, multiphysics) are written to "
                    "decompose across nodes with MPI, so small domains and a "
                    "fast fabric suit them better."
                ),
                standard=(
                    "On every board, NVLink fuses the four Rubin GPUs into "
                    "one NVL4 domain: each GPU can read and write the others' "
                    "HBM4 at NVLink speed. The per-board counter snaps from "
                    "zero to four atomically, and four is its ceiling. The "
                    "rack now holds 36 small domains rather than one large "
                    "one. That is the deliberate contrast with the XE9712 "
                    "twin, whose NVL72 rack fuses 72 GPUs into a single "
                    "domain for trillion-parameter models. HPC codes "
                    "(climate, molecular dynamics, multiphysics) are written "
                    "to decompose across many nodes and exchange halos over "
                    "MPI, so a small domain, native FP64, and a fast "
                    "scale-out fabric fit them better than one giant domain "
                    "would. NVIDIA has not published the NVL4 board's link "
                    "topology; the counter tracks the domain, not the wiring."
                ),
                technical=(
                    "NVLink fuses 4× Rubin per board: gpusInDomain 0 to 4 "
                    "atomically, ceiling 4; domainsFused 0 to 36. Contrast "
                    "NVL72 (XE9712): here scale-up is deliberately small, "
                    "matching MPI-decomposed HPC codes; board link topology "
                    "unpublished."
                ),
                expert=(
                    "NVL4 fuse: 4 GPUs/domain, 36 domains/rack, atomic, "
                    "ceiling 4. Small scale-up by design; MPI does the rest."
                ),
            ),
            active=PLANT + BRANCHES + GPUS + NVLINKS,
            per_board=_FUSED,
            flow_lpm=DESIGN_FLOW_LPM,
            elapsed=2040,
            cost=2,
            fused=True,
        ),
        _state(
            step=7,
            phase="fabric",
            label=L(
                standard="SuperNICs join the scale-out fabric",
                novice="Network cards (SuperNICs) join the boards together",
            ),
            description=L(
                novice=(
                    "Each board now connects to the others, and to other "
                    "racks, through its network cards, called SuperNICs. "
                    "This is how the 36 small groups of four chips work "
                    "together on one big problem: not by wiring them into "
                    "one giant group, but by giving them a very fast network. "
                    "At the Doudna supercomputer being built for the US "
                    "Department of Energy, that network is NVIDIA's "
                    "Quantum-X800 InfiniBand. The network cards make heat "
                    "too, and they sit on the same liquid channel as the "
                    "chips: still no fans, still zero heat into the air."
                ),
                plain=(
                    "The ConnectX-9 SuperNICs on every board train their "
                    "links onto the scale-out fabric, and the 36 NVL4 "
                    "domains can now work as one machine the way HPC "
                    "clusters always have: over the network, with RDMA "
                    "(remote direct memory access, which moves data without "
                    "the CPU). At NERSC's Doudna the fabric is NVIDIA "
                    "Quantum-X800 InfiniBand. The NICs are cold-plated like "
                    "everything else, so the air term stays zero."
                ),
                standard=(
                    "The ConnectX-9 SuperNICs on every board train their "
                    "links onto the scale-out fabric. This is where the "
                    "small domains become one machine, the way HPC clusters "
                    "always have: over the network, with RDMA (remote direct "
                    "memory access; the NIC moves data into another node's "
                    "memory without involving either CPU). NVIDIA quotes "
                    "1.6 Tb/s of network bandwidth per Rubin GPU for the "
                    "platform; the NIC count per NVL4 board is not "
                    "published. At NERSC's Doudna, Dell's release names "
                    "NVIDIA Quantum-X800 InfiniBand as the fabric, the "
                    "credit-based, lossless network the QuantumX800 twin "
                    "models. The NICs sit on their board's cold-plate "
                    "branch too: another few kilowatts, all of it in the "
                    "coolant."
                ),
                technical=(
                    "ConnectX-9 SuperNICs link-train to the scale-out fabric "
                    "(Quantum-X800 InfiniBand at Doudna); NVIDIA quotes "
                    "1.6 Tb/s per Rubin GPU, NIC count per NVL4 board "
                    "unpublished. Inter-domain traffic is RDMA/MPI from "
                    "here. NICs cold-plated; airWatts == 0."
                ),
                expert=(
                    "ConnectX-9 up, Quantum-X800 at Doudna. 36 domains "
                    "joined by fabric, not NVLink. NICs on the plates."
                ),
            ),
            active=PLANT + BRANCHES + NVLINKS + NICS,
            per_board=_FABRIC,
            flow_lpm=DESIGN_FLOW_LPM,
            elapsed=2100,
            cost=2,
            fused=True,
            fabric=True,
        ),
        _state(
            step=8,
            phase="load",
            label="Full load — every watt leaves in liquid",
            description=L(
                novice=(
                    "A big job starts, perhaps a climate simulation, and the "
                    "whole rack goes to full power: about 300 kilowatts in "
                    "this model, the amount Dell says the rack is built to "
                    "handle, and enough to run a couple of hundred homes. "
                    "Now look at the counters. The heat carried away by the "
                    "liquid is exactly equal to the power going in, down to "
                    "the last watt. The heat carried away by air is zero. "
                    "Not small: zero, because there is nothing in the rack "
                    "that could move air. All that heat leaves through one "
                    "warm pipe and goes to the building's water, where it "
                    "can even be reused to heat buildings."
                ),
                plain=(
                    "A job ramps the rack to full load, about 300 kW here "
                    "(illustrative, at Dell's 'more than 300 kW' rack "
                    "figure). The ledger is the whole idea: the heat into "
                    "the coolant equals the electrical load exactly, and the "
                    "heat into air is zero, not small, because no fan exists "
                    "to move it. At fixed flow the coolant's rise across the "
                    "rack climbs to about 10 °C, and every watt leaves "
                    "through the return manifold to facility water."
                ),
                standard=(
                    "A job ramps the rack to full load: about 300 kW in this "
                    "illustrative trace, at Dell's figure of more than 300 "
                    "kW supported per rack. This is the step the twin exists "
                    "for. The heat into the coolant equals the electrical "
                    "load exactly, with no tolerance, and the heat into air "
                    "is zero: not a small remainder a CRAH unit (the room's "
                    "air handler) mops up, but nothing, because nothing in "
                    "the trays can move air. It is the IR7000 twin's heat "
                    "balance with its air term deleted. At the same pump "
                    "flow as before the first watt, the coolant now rises "
                    "about 10 °C across the rack (Q = ṁ·cp·ΔT, "
                    "illustrative PG25-class coolant), and all of it leaves "
                    "through one return manifold to facility water, where "
                    "warm-water cooling or heat reuse can take it."
                ),
                technical=(
                    "Load to ~300 kW (illustrative; Dell: >300 kW/rack). "
                    "liquidWatts == itWatts exactly, airWatts == 0: the "
                    "IR7000 balance, air term deleted. Fixed ~450 L/min, "
                    "ΔT ≈ 10 °C from Q = ṁ·cp·ΔT (PG25-class, "
                    "illustrative). Single heat exit: return manifold."
                ),
                expert=(
                    "~300 kW. liquid = IT exactly, air = 0. "
                    "ΔT ≈ 10 °C at 450 L/min. One heat exit."
                ),
            ),
            active=PLANT + _EVERYTHING_BUT_PLANT,
            per_board=_FULL,
            flow_lpm=DESIGN_FLOW_LPM,
            elapsed=2400,
            cost=3,
            fused=True,
            fabric=True,
        ),
        _state(
            step=9,
            phase="steady",
            label="Steady state — still no fans, still no air",
            description=L(
                novice=(
                    "An hour later the rack is still running flat out, and "
                    "the counters have not changed their story: power in "
                    "equals heat into the liquid, heat into the air is zero, "
                    "and the number of fans is zero. Each board's group of "
                    "four chips is still four, working with the other 35 "
                    "boards over the network. This is the whole design in "
                    "two ideas: take the fans out entirely, and keep each "
                    "group of chips small while the network joins them up. "
                    "Remember this is a model of an announced machine; Dell "
                    "says the XE8812 will be available in early 2027."
                ),
                plain=(
                    "An hour on, at steady full load, the ledger still "
                    "closes: liquid heat equals electrical load, air heat is "
                    "zero, fans installed is zero. Each board's domain is "
                    "still four GPUs, and the 36 domains work together over "
                    "the fabric. The two ideas of the platform, in two "
                    "numbers: no fans, and a small NVLink domain with the "
                    "network doing the rest. Announced June 2026; Dell says "
                    "available early 2027."
                ),
                standard=(
                    "An hour into the job, at steady full load, the ledger "
                    "still closes exactly: liquid heat equals electrical "
                    "load, air heat is zero, and fans installed is zero, as "
                    "it was when the rack was dry. The per-board domain "
                    "still reads four, and the 36 domains run as one machine "
                    "over the fabric. Those are the platform's two bets, and "
                    "both are about what it leaves out: no fans, so every "
                    "watt is in one pipe where it can be measured, rejected "
                    "with warm water, or reused; and no giant NVLink domain, "
                    "because the codes this rack is for already scale over "
                    "the network. Dell announced the XE8812 on June 22, "
                    "2026 and says it will be globally available in early "
                    "2027; the numbers here are illustrative."
                ),
                technical=(
                    "Steady at ~300 kW: liquidWatts == itWatts, airWatts == "
                    "0, fansInstalled == 0 on every step; gpusInDomain 4, "
                    "domainsFused 36, fabric up. Announced 2026-06-22, GA "
                    "early 2027 (Dell). Illustrative values."
                ),
                expert=(
                    "Steady ~300 kW. Air 0, fans 0, domain 4 × 36. "
                    "Announced; GA early 2027."
                ),
            ),
            active=PLANT + _EVERYTHING_BUT_PLANT,
            per_board=_FULL,
            flow_lpm=DESIGN_FLOW_LPM,
            elapsed=6000,
            fused=True,
            fabric=True,
        ),
    ]
