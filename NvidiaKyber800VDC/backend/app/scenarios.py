"""Failure scenario: one facility rectifier module trips at full load.

A second pure trace over the same map as ``engine.simulate()``. It does
not start from a dark rack: step 0 is the energisation trace's last step, a
megawatt on the busbar. Then one of four rectifier modules trips. Storage
on the DC bus carries the missing quarter while the rack is told to shed
load, the rack settles at three quarters of its power, and the ledger
closes on every step with the storage and the shortfall as their own rows.

Every watt is the engine's own ``ledger()`` run at the power each part of
the path carries. On a step where storage is helping, the stages upstream
of the rack (rectifier, busway) carry what the three remaining modules
supply and the stages from the rack busbar onward carry the full megawatt,
so

    grid + storage == delivered + loss        (exactly, in integer watts)

Same purity rule as the engine (AST-checked in ``tests/test_scenarios.py``):
no FastAPI, no IO, no timers, no randomness.

What is sourced and what is not. NVIDIA's October 2025 white paper puts
energy storage directly on the DC bus and layers it by timescale
(capacitors below a tenth of a second, a mix of technologies to about ten
seconds, batteries beyond); it describes that storage for smoothing load
swings. That the same storage carries a tripped rectifier's share, the
ten seconds it does so here, the four equal modules with no spare, the
load-shed step and every timing are this twin's reading and are
illustrative. A real plant would normally carry a spare module (the white
paper's rectifier strings are about 1.5 MVA each, more than this rack), so
that one trip costs nothing; the trace sizes the plant with no spare so
that the cost of a shortfall can be read.
"""

from __future__ import annotations

from .anatomy import BUS_VOLTS, CF_BUS_VOLTS
from .engine import (
    RATED_BUSBAR_WATTS,
    STAGES_54,
    STAGES_800,
    busbar_amps,
    busbar_copper_kg,
    conductor_mm2,
    conversion_stages,
    in_rack_ac_dc_conversions,
    ledger,
)
from .leveling import L
from .models import RectifierTripState, ScenarioInfo, SourceLink

SCENARIO_ID = "rectifier-trips"
DEFAULT_ID = "energise"

PHASE_ORDER = ["steady", "trip", "ride-through", "shed", "degraded"]

#: Illustrative: the megawatt is made by four equal rectifier modules with
#: no spare. Each carries a quarter of the busbar power.
RECTIFIER_MODULES = 4
MODULE_BUSBAR_WATTS = RATED_BUSBAR_WATTS // RECTIFIER_MODULES   # 250,000
#: What the rack is capped to once it has shed load: what three modules carry.
DEGRADED_BUSBAR_WATTS = RATED_BUSBAR_WATTS - MODULE_BUSBAR_WATTS  # 750,000

#: Index of the first stage inside the rack (the pinned rack busbar): the
#: point where bus storage's power joins the path in this model.
_RACK = next(i for i, s in enumerate(STAGES_800) if s.pinned)

#: Illustrative seconds since the trace began.
T_TRIP = 60
T_RIDE = 62
T_SHED = 70       # storage carried the gap for 10 s
T_DEGRADED = 370

_PAPER = SourceLink(
    label=(
        "NVIDIA white paper: 800 VDC Architecture for Next-Generation AI "
        "Infrastructure (October 2025): storage on the DC bus by timescale; "
        "rectifier strings of about 1.5 MVA"
    ),
    url="https://dam-cdn.nvd.orangelogic.com/AssetLink/qq0vy0u48xfr0c81i2m1781pwea64n8v.pdf",
)
_BLOG = SourceLink(
    label=(
        "NVIDIA technical blog: Building the 800 VDC ecosystem for "
        "efficient, scalable AI factories (October 13, 2025)"
    ),
    url="https://developer.nvidia.com/blog/building-the-800-vdc-ecosystem-for-efficient-scalable-ai-factories",
)

ENERGISE_INFO = ScenarioInfo(
    id=DEFAULT_ID,
    name="Energise the path",
    summary=(
        "One megawatt's path from the grid to a GPU at 800 V DC, energised "
        "from the grid inward, with every stage's loss as a ledger row."
    ),
    hero_metric="AC-to-DC conversions in the rack",
    basis=(
        "The architecture is NVIDIA's, announced and not in volume service. "
        "Stage efficiencies, current density and timings are illustrative."
    ),
    sources=[_PAPER],
)

SCENARIO = ScenarioInfo(
    id=SCENARIO_ID,
    name="A rectifier trips at full load",
    summary=(
        "One of four rectifier modules trips with a megawatt on the busbar. "
        "Bus storage carries the gap, the rack sheds a quarter of its load, "
        "and the ledger closes on every step."
    ),
    hero_metric="watts the ledger cannot account for",
    basis=(
        "Documented: NVIDIA's white paper puts energy storage directly on "
        "the 800 V bus and layers it by timescale, and describes rectifier "
        "strings of about 1.5 MVA. This twin's reading: that the storage "
        "carries a tripped module's share, for ten seconds; four equal "
        "modules with no spare; the load shed; every timing and every "
        "stage efficiency. A real plant would normally carry a spare "
        "module, and then one trip would cost nothing."
    ),
    sources=[_PAPER, _BLOG],
)

SCENARIOS = [ENERGISE_INFO, SCENARIO]

_ALL = [
    "grid", "rectifier", "protection", "busway", "storage", "rack-feed",
    "rack-busbar", "dcdc", "vrm", "gpu",
]
_TRIPPED = [r for r in _ALL if r != "rectifier"]

#: What the silicon gets with all four modules at the rated megawatt.
FULL_DELIVERED_WATTS = ledger(RATED_BUSBAR_WATTS, STAGES_800, BUS_VOLTS)[-1].out_watts


def _state(
    *,
    step: int,
    phase: str,
    label: str,
    description: str,
    active: list[str],
    failed: list[str],
    busbar_watts: int,
    storage_watts: int,
    modules_online: int,
    elapsed: int,
    cost: int = 1,
) -> RectifierTripState:
    """One state. ``busbar_watts`` is what enters the rack busbar;
    ``storage_watts`` of it comes from bus storage and the rest from the
    rectifier, so the stages upstream of the rack are run at the difference."""
    downstream = ledger(busbar_watts, STAGES_800, BUS_VOLTS)[_RACK:]
    upstream = ledger(busbar_watts - storage_watts, STAGES_800, BUS_VOLTS)[:_RACK]
    cf = ledger(busbar_watts, STAGES_54, CF_BUS_VOLTS)
    grid = upstream[0].in_watts
    delivered = downstream[-1].out_watts
    loss = sum(r.loss_watts for r in upstream) + sum(r.loss_watts for r in downstream)
    return RectifierTripState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active,
        bus_volts=BUS_VOLTS,
        insulation_verified=True,
        busbar_watts=busbar_watts,
        grid_watts=grid,
        delivered_watts=delivered,
        loss_watts=loss,
        busbar_amps=round(busbar_amps(busbar_watts, BUS_VOLTS), 1),
        conversion_stages=conversion_stages(STAGES_800),
        in_rack_ac_dc_conversions=in_rack_ac_dc_conversions(STAGES_800),
        conductor_mm2=round(conductor_mm2(BUS_VOLTS), 1),
        busbar_copper_kg=round(busbar_copper_kg(BUS_VOLTS), 1),
        cf_grid_watts=cf[0].in_watts,
        cf_loss_watts=sum(r.loss_watts for r in cf),
        cf_busbar_amps=round(busbar_amps(busbar_watts, CF_BUS_VOLTS), 1),
        cf_conversion_stages=conversion_stages(STAGES_54),
        cf_in_rack_ac_dc_conversions=in_rack_ac_dc_conversions(STAGES_54),
        cf_conductor_mm2=round(conductor_mm2(CF_BUS_VOLTS), 1),
        cf_busbar_copper_kg=round(busbar_copper_kg(CF_BUS_VOLTS), 1),
        elapsed_seconds=elapsed,
        cycle_cost=cost,
        failed_regions=failed,
        rectifier_modules_total=RECTIFIER_MODULES,
        rectifier_modules_online=modules_online,
        rectifier_capacity_watts=modules_online * MODULE_BUSBAR_WATTS,
        storage_watts=storage_watts,
        supply_watts=grid + storage_watts,
        ledger_gap_watts=grid + storage_watts - delivered - loss,
        delivered_shortfall_watts=FULL_DELIVERED_WATTS - delivered,
    )


def simulate_rectifier_trips() -> list[RectifierTripState]:
    """Full load, a trip, the ride-through, the shed, the new steady state."""
    return [
        _state(
            step=0,
            phase="steady",
            label="Full load: a megawatt on the busbar, four modules sharing it",
            description=L(
                novice=(
                    "This story starts where the other one ends. The rack "
                    "is running flat out, with a million watts on its "
                    "busbar. In this story the big converter that turns "
                    "the grid's alternating current into 800 volts of "
                    "direct current is built from four equal modules, and "
                    "each one carries a quarter of the load. There is no "
                    "spare, which a real site would normally have; it is "
                    "left out here so you can see what losing one costs. "
                    "A battery store hangs on the 800 volt bus, doing "
                    "nothing for now. The grid supplies 1,020,331 watts, "
                    "896,768 of them reach the chips, and the rest is lost "
                    "as heat on the way."
                ),
                standard=(
                    "The energisation trace's last step: 1 MW on the rack "
                    "busbar, 1,020,331 W from the grid, 896,768 W "
                    "delivered, 123,563 W lost across five stages. For "
                    "this scenario the perimeter rectifier is four equal "
                    "modules, each carrying 250 kW of busbar power, with "
                    "no spare (illustrative; a real plant would normally "
                    "have one). Storage on the bus supplies 0 W. The "
                    "ledger reads grid + storage = delivered + loss with "
                    "no remainder."
                ),
                expert=(
                    "Steady, 1 MW busbar. 4 of 4 modules, no spare. Grid "
                    "1,020,331 W, delivered 896,768 W, storage 0."
                ),
            ),
            active=list(_ALL),
            failed=[],
            busbar_watts=RATED_BUSBAR_WATTS,
            storage_watts=0,
            modules_online=RECTIFIER_MODULES,
            elapsed=0,
        ),
        _state(
            step=1,
            phase="trip",
            label="One module trips, and storage fills the gap at once",
            description=L(
                novice=(
                    "One of the four converter modules switches itself "
                    "off, as protective equipment does when it detects a "
                    "fault. The three that are left can carry 750,000 "
                    "watts between them. The rack still wants a million. "
                    "The missing 250,000 watts comes from the battery "
                    "store on the bus, straight away, because it is "
                    "already connected at 800 volts and needs no "
                    "conversion to help. The chips notice nothing: they "
                    "still get 896,768 watts. The converter is drawn in "
                    "red. The sums still balance: what the grid and the "
                    "store put in equals what the chips get plus what is "
                    "lost."
                ),
                standard=(
                    "One rectifier module trips. Three remain, good for "
                    "750 kW of busbar power. The bus storage, which is "
                    "DC-coupled and needs no inverter, supplies the other "
                    "250,000 W. Rack busbar power is unchanged at 1 MW and "
                    "the silicon still receives 896,768 W. The grid now "
                    "supplies 765,248 W: the rectifier and busway are run "
                    "at 750 kW, the rack stages at the full megawatt. "
                    "Ledger: 765,248 + 250,000 = 896,768 + 118,480. "
                    "Documented: storage on the DC bus. That it carries a "
                    "tripped module's share is this twin's reading."
                ),
                expert=(
                    "3 of 4 modules. Storage 250 kW, grid 765,248 W, "
                    "busbar 1 MW, delivered unchanged. Gap 0."
                ),
            ),
            active=list(_TRIPPED),
            failed=["rectifier"],
            busbar_watts=RATED_BUSBAR_WATTS,
            storage_watts=MODULE_BUSBAR_WATTS,
            modules_online=RECTIFIER_MODULES - 1,
            elapsed=T_TRIP,
        ),
        _state(
            step=2,
            phase="ride-through",
            label="Riding through: storage holds while the rack is told to shed",
            description=L(
                novice=(
                    "The battery store cannot do this for long. It is "
                    "there to cover seconds, not hours. So while it holds "
                    "the load, the site's control system tells the rack to "
                    "use less power. Every number is the same as a moment "
                    "ago: a million watts on the busbar, 250,000 of them "
                    "from the store. What is being spent is time. In this "
                    "story the store has ten seconds, a figure chosen for "
                    "the story, and the rack must be down to what three "
                    "modules can supply before those seconds run out."
                ),
                standard=(
                    "Storage continues to supply 250,000 W while the "
                    "facility signals the rack to cap its power. The "
                    "figures are those of the previous step; the ledger "
                    "still closes with storage as its own source row. "
                    "NVIDIA's white paper layers bus storage by timescale, "
                    "with a mix of technologies out to about ten seconds; "
                    "the ten seconds of ride-through here, and the "
                    "load-shed signal, are this twin's."
                ),
                expert="Storage 250 kW held; cap signalled. Numbers as previous step.",
            ),
            active=list(_TRIPPED),
            failed=["rectifier"],
            busbar_watts=RATED_BUSBAR_WATTS,
            storage_watts=MODULE_BUSBAR_WATTS,
            modules_online=RECTIFIER_MODULES - 1,
            elapsed=T_RIDE,
            cost=3,
        ),
        _state(
            step=3,
            phase="shed",
            label="The rack sheds a quarter: 750 kW on the busbar, storage off",
            description=L(
                novice=(
                    "The rack slows its chips until it draws 750,000 "
                    "watts, which is what the three working modules can "
                    "give. The battery store stops supplying and goes "
                    "back to waiting. The current on the busbar falls "
                    "from 1,250 amps to 937.5. The chips now get 672,619 "
                    "watts, which is 224,149 fewer than at full load. "
                    "That number is the cost of the trip: the work goes "
                    "on, more slowly. Nothing was switched off, and the "
                    "sums still balance to the watt."
                ),
                standard=(
                    "The rack caps itself at 750 kW of busbar power, the "
                    "capacity of three modules, and storage returns to "
                    "0 W. Busbar current falls from 1,250 A to 937.5 A. "
                    "The whole path is now run at 750 kW: 765,248 W from "
                    "the grid, 672,619 W delivered, 92,629 W lost. "
                    "Delivered power is 224,149 W below full load. The "
                    "ledger closes: 765,248 + 0 = 672,619 + 92,629."
                ),
                expert=(
                    "Busbar 750 kW, 937.5 A. Storage 0. Delivered "
                    "672,619 W, 224,149 W under full load."
                ),
            ),
            active=list(_TRIPPED),
            failed=["rectifier"],
            busbar_watts=DEGRADED_BUSBAR_WATTS,
            storage_watts=0,
            modules_online=RECTIFIER_MODULES - 1,
            elapsed=T_SHED,
            cost=2,
        ),
        _state(
            step=4,
            phase="degraded",
            label="Degraded steady state: three modules, every ledger closed",
            description=L(
                novice=(
                    "The rack keeps running at three quarters of its power "
                    "until someone replaces the module. Look back over "
                    "the whole story. On every step, the watts going in, "
                    "from the grid and from the battery store, equal the "
                    "watts reaching the chips plus the watts lost as heat. "
                    "The count of unexplained watts never left zero. The "
                    "trip did not break the accounting. It moved a quarter "
                    "of the supply to the store for ten seconds, and then "
                    "took 224,149 watts away from the chips. The same trip "
                    "in today's 54 volt design would shed the same quarter "
                    "and still carry 13,888.9 amps on its busbar, where "
                    "this one carries 937.5."
                ),
                standard=(
                    "The new steady state: three of four modules, 750 kW "
                    "on the busbar, 672,619 W at the silicon, 224,149 W "
                    "below full load until the module is replaced. On "
                    "every step of the trace grid + storage equalled "
                    "delivered + loss exactly, so ledgerGapWatts read 0 "
                    "throughout: the storage and the shortfall are rows, "
                    "not a remainder. The 54 V counterfactual at the same "
                    "750 kW would carry 13,888.9 A on its busbar against "
                    "937.5 A here. With a spare module, which a real plant "
                    "would normally have, the trip would have cost "
                    "nothing; this trace has none by choice."
                ),
                expert=(
                    "3 of 4 modules, 750 kW, delivered 672,619 W "
                    "(shortfall 224,149 W). Ledger gap 0 on every step."
                ),
            ),
            active=list(_TRIPPED),
            failed=["rectifier"],
            busbar_watts=DEGRADED_BUSBAR_WATTS,
            storage_watts=0,
            modules_online=RECTIFIER_MODULES - 1,
            elapsed=T_DEGRADED,
        ),
    ]
