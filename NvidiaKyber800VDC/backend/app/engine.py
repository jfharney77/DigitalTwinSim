"""Pure power-path engine for the NVIDIA 800 VDC / Kyber twin.

``simulate()`` returns the deterministic trace of one megawatt's path being
energised from the grid to a GPU. Same purity rule as every other twin in
this repo: no FastAPI, no IO, no timers, no randomness. The frontend owns
the playback clock, and each ``PowerPathState`` is plain data the renderer
consumes. ``cycle_cost`` marks the long stage (insulation check and
precharge of the 800 V bus) so the UI dwells on it.

The one idea is arithmetic, so the engine is mostly three small functions.

``ledger(busbar_watts, stages)`` walks a table of stages and returns one
row per stage with ``in == out + loss`` in integer watts. The megawatt is
pinned where both architectures have it, at the input of the rack busbar:
stages upstream of it are walked backward to find what the grid must
supply, stages from it onward are walked forward to find what reaches the
silicon. Each row's output is the next row's input, so the whole path
closes: grid == delivered + sum(loss), with no tolerance.

``busbar_amps`` is I = P/V. ``busbar_loss_watts`` is I squared R for a
copper busbar sized for the rated megawatt at one current density, so the
54 V busbar's loss is computed from its 18.5 kA, not asserted.

The hero counter ``in_rack_ac_dc_conversions`` is counted from the stage
table (kind ``acdc`` in zone ``rack``): 0 for the 800 V path, 1 for the
54 V counterfactual run through the same functions.

Stage efficiencies, the current density, the busbar length and all timings
are illustrative; the two bus voltages and the megawatt are the
architectures' own (project scope guardrail: a correct mental model over
measured numbers).
"""

from __future__ import annotations

from typing import NamedTuple

from .anatomy import BUS_VOLTS, CF_BUS_VOLTS
from .leveling import L
from .models import CONVERSION_KINDS, Arithmetic, LedgerRow, PowerPathState

#: The megawatt: power entering the rack busbar at full load. NVIDIA's own
#: copper example is "a 1 MW rack".
RATED_BUSBAR_WATTS = 1_000_000
#: Light load: the idle level in NVIDIA's October 2025 white paper, about
#: 30% of rack power.
IDLE_BUSBAR_WATTS = 300_000

# Illustrative busbar sizing, the same for both architectures so that the
# only thing that differs is the voltage.
CURRENT_DENSITY_A_PER_MM2 = 3.0
BUSBAR_LENGTH_M = 2.0
COPPER_DENSITY_KG_PER_MM3 = 8.96e-6
COPPER_RESISTIVITY_OHM_M = 1.72e-8


class Stage(NamedTuple):
    """One stage of a power path. ``eff_permille`` is an illustrative
    efficiency in parts per thousand, or None for the rack busbar, whose
    loss is computed from its resistance. ``pinned`` marks the stage whose
    input is the megawatt."""

    id: str
    label: str
    kind: str
    zone: str
    from_label: str
    to_label: str
    eff_permille: int | None
    region_id: str | None
    pinned: bool = False


#: NVIDIA's 800 V DC path, as the native facility design describes it.
STAGES_800: tuple[Stage, ...] = (
    Stage("mv-rectifier", "Perimeter rectifier", "acdc", "facility",
          "13.8 kV AC", "800 V DC", 985, "rectifier"),
    Stage("dc-busway", "Row busway", "conductor", "row",
          "800 V DC", "800 V DC", 995, "busway"),
    Stage("rack-busbar", "Rack busbar", "conductor", "rack",
          "800 V DC", "800 V DC", None, "rack-busbar", True),
    Stage("dcdc-64", "64:1 DC/DC at the load", "dcdc", "rack",
          "800 V DC", "12 V DC", 975, "dcdc"),
    Stage("vrm", "Regulator at the chip", "dcdc", "rack",
          "12 V DC", "core voltage", 920, "vrm"),
)

#: Today's path, as NVIDIA's May 2025 post describes it: a transformer to
#: 415 V AC and a UPS in the power room, AC through the hall, power shelves
#: in the rack making 54 V DC for a busbar.
STAGES_54: tuple[Stage, ...] = (
    Stage("mv-transformer", "Transformer", "transform", "facility",
          "13.8 kV AC", "415 V AC", 990, None),
    Stage("ups-rectifier", "UPS rectifier", "acdc", "facility",
          "415 V AC", "UPS DC link", 987, None),
    Stage("ups-inverter", "UPS inverter", "dcac", "facility",
          "UPS DC link", "415 V AC", 987, None),
    Stage("ac-busway", "Row busway", "conductor", "row",
          "415 V AC", "415 V AC", 995, None),
    Stage("psu-shelf", "In-rack power shelves", "acdc", "rack",
          "415 V AC", "54 V DC", 975, "ghost-shelf"),
    Stage("busbar-54", "Rack busbar", "conductor", "rack",
          "54 V DC", "54 V DC", None, "ghost-busbar", True),
    Stage("ibc", "Intermediate bus converter", "dcdc", "rack",
          "54 V DC", "12 V DC", 975, None),
    Stage("vrm", "Regulator at the chip", "dcdc", "rack",
          "12 V DC", "core voltage", 920, None),
)


def busbar_amps(watts: int, volts: int) -> float:
    """I = P / V."""
    return watts / volts


def conductor_mm2(volts: int) -> float:
    """Cross-section of one busbar conductor sized for the rated megawatt."""
    return busbar_amps(RATED_BUSBAR_WATTS, volts) / CURRENT_DENSITY_A_PER_MM2


def busbar_copper_kg(volts: int) -> float:
    """Copper in the busbar pair (two conductors) at that cross-section."""
    length_mm = BUSBAR_LENGTH_M * 1000.0
    return conductor_mm2(volts) * length_mm * 2 * COPPER_DENSITY_KG_PER_MM3


def busbar_loss_watts(watts: int, volts: int) -> int:
    """I squared R in the busbar pair, to the nearest watt. The conductor is
    sized once, for the rated megawatt, so R is fixed and the loss falls
    with the square of the current at part load."""
    area_m2 = conductor_mm2(volts) * 1e-6
    resistance = COPPER_RESISTIVITY_OHM_M * (2 * BUSBAR_LENGTH_M) / area_m2
    amps = busbar_amps(watts, volts)
    return min(watts, round(amps * amps * resistance))


def ledger(busbar_watts: int, stages: tuple[Stage, ...], volts: int) -> list[LedgerRow]:
    """One row per stage, in integer watts, with the megawatt pinned at the
    input of the stage marked ``pinned``. Upstream stages are walked
    backward (input = output / efficiency, rounded up), the pinned stage
    and everything after it forward (output = input x efficiency, rounded
    down). Loss is input minus output in both directions, and adjacent rows
    share the watt figure between them."""
    pin = next(i for i, s in enumerate(stages) if s.pinned)
    ins: dict[int, int] = {}
    outs: dict[int, int] = {}

    out_w = busbar_watts
    for i in range(pin - 1, -1, -1):
        eff = stages[i].eff_permille
        assert eff is not None, "only the rack busbar's loss is computed from resistance"
        outs[i] = out_w
        ins[i] = -(-out_w * 1000 // eff)
        out_w = ins[i]

    in_w = busbar_watts
    for i in range(pin, len(stages)):
        eff = stages[i].eff_permille
        ins[i] = in_w
        if eff is None:
            outs[i] = in_w - busbar_loss_watts(in_w, volts)
        else:
            outs[i] = in_w * eff // 1000
        in_w = outs[i]

    return [
        LedgerRow(
            id=s.id,
            label=s.label,
            kind=s.kind,
            zone=s.zone,
            from_label=s.from_label,
            to_label=s.to_label,
            in_watts=ins[i],
            out_watts=outs[i],
            loss_watts=ins[i] - outs[i],
            efficiency_permille=s.eff_permille,
            region_id=s.region_id,
        )
        for i, s in enumerate(stages)
    ]


def conversion_stages(stages: tuple[Stage, ...]) -> int:
    """Conversions between the grid and the silicon: AC-DC, DC-AC, DC-DC.
    Transformers and conductors are not conversions."""
    return sum(1 for s in stages if s.kind in CONVERSION_KINDS)


def in_rack_ac_dc_conversions(stages: tuple[Stage, ...]) -> int:
    """AC-to-DC conversions that happen inside the compute rack."""
    return sum(1 for s in stages if s.kind == "acdc" and s.zone == "rack")


def arithmetic() -> Arithmetic:
    """Both ledgers' totals at the rated megawatt, for the UI's table."""
    rows = ledger(RATED_BUSBAR_WATTS, STAGES_800, BUS_VOLTS)
    cf = ledger(RATED_BUSBAR_WATTS, STAGES_54, CF_BUS_VOLTS)
    return Arithmetic(
        rated_busbar_watts=RATED_BUSBAR_WATTS,
        bus_volts=BUS_VOLTS,
        cf_bus_volts=CF_BUS_VOLTS,
        current_density_a_per_mm2=CURRENT_DENSITY_A_PER_MM2,
        busbar_length_m=BUSBAR_LENGTH_M,
        grid_watts=rows[0].in_watts,
        cf_grid_watts=cf[0].in_watts,
        delivered_watts=rows[-1].out_watts,
        cf_delivered_watts=cf[-1].out_watts,
        end_to_end_percent=round(100 * rows[-1].out_watts / rows[0].in_watts, 1),
        cf_end_to_end_percent=round(100 * cf[-1].out_watts / cf[0].in_watts, 1),
    )


def _state(
    *,
    step: int,
    phase: str,
    label: str,
    description: str,
    active: list[str],
    busbar_watts: int,
    elapsed: int,
    bus_live: bool,
    cost: int = 1,
) -> PowerPathState:
    rows = ledger(busbar_watts, STAGES_800, BUS_VOLTS)
    cf = ledger(busbar_watts, STAGES_54, CF_BUS_VOLTS)
    return PowerPathState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active,
        bus_volts=BUS_VOLTS if bus_live else 0,
        insulation_verified=bus_live,
        busbar_watts=busbar_watts,
        grid_watts=rows[0].in_watts,
        delivered_watts=rows[-1].out_watts,
        loss_watts=sum(r.loss_watts for r in rows),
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
    )


_FACILITY = ["grid", "rectifier", "protection"]
_ROW = ["busway", "storage"]
_RACK_IN = ["rack-feed", "rack-busbar"]
_LOAD_SIDE = ["dcdc", "vrm", "gpu"]


def simulate() -> list[PowerPathState]:
    """One megawatt's path, energised from the grid inward, as pure data."""
    return [
        _state(
            step=0,
            phase="off",
            label="De-energised: a megawatt rack and no power yet",
            description=L(
                novice=(
                    "Nothing is switched on. On the right is a rack of AI "
                    "chips that will want a million watts, about what a "
                    "thousand homes use. On the left is the electricity "
                    "grid. This twin follows the power between them in a "
                    "design NVIDIA has announced, where the power travels "
                    "at 800 volts of direct current. Before anything "
                    "starts, look at the counters. They already compare "
                    "two designs: this one, and the 54 volt design racks "
                    "use today. The count of AC-to-DC conversions inside "
                    "the rack is 0 here and 1 there, because that count is "
                    "a fact about how each design is built, not about "
                    "whether it is on. NVIDIA planned this for 2027; it is "
                    "not in everyday use."
                ),
                plain=(
                    "Everything is off. The rack on the right will draw "
                    "one megawatt; the grid is on the left. The counters "
                    "already show the two designs side by side, because "
                    "the conversion counts are properties of the design: "
                    "the 800 V path has no AC-to-DC conversion in the rack "
                    "and the 54 V path has one. The copper figures are "
                    "also fixed, sized for the megawatt. NVIDIA announced "
                    "this architecture for its Kyber rack; it is not in "
                    "volume service."
                ),
                standard=(
                    "Everything is de-energised. The rack on the right is "
                    "rated for one megawatt on its busbar, the round "
                    "figure NVIDIA's own copper example uses; the grid is "
                    "on the left. The structural counters are already "
                    "meaningful, because they are counted from each "
                    "design's stage table and not from what is switched "
                    "on: three conversions between grid and silicon here "
                    "against five in the 54 V path, and zero AC-to-DC "
                    "conversions inside the rack against one. The "
                    "conductor figures are design values too, sized for "
                    "the megawatt at an illustrative 3 A per square "
                    "millimetre. NVIDIA announced the architecture in May "
                    "2025 for Kyber and dated volume production to 2027; "
                    "July 2026 reports put Kyber in 2028."
                ),
                technical=(
                    "De-energised. Rated 1 MW at the rack busbar input. "
                    "Structural counters are counted from the stage "
                    "tables: conversionStages 3 vs 5, "
                    "inRackAcDcConversions 0 vs 1. Conductor figures are "
                    "sized for 1 MW at 3 A/mm² (illustrative): 416.7 vs "
                    "6,172.8 mm² per conductor. Announced for Kyber; not "
                    "in volume."
                ),
                expert=(
                    "Off. Stage tables: 3 vs 5 conversions, in-rack AC/DC "
                    "0 vs 1. Announced, not shipping in volume."
                ),
            ),
            active=[],
            busbar_watts=0,
            elapsed=0,
            bus_live=False,
        ),
        _state(
            step=1,
            phase="grid",
            label="Medium-voltage AC arrives at the perimeter",
            description=L(
                novice=(
                    "The grid connection is switched on. Power arrives as "
                    "alternating current, which reverses direction many "
                    "times a second, at a high voltage: 13,800 volts in "
                    "NVIDIA's example. In a data centre today this "
                    "alternating current would keep going, through a "
                    "transformer and a battery backup system, across the "
                    "hall and into every rack. In this design it stops at "
                    "the edge of the building. This block is the only "
                    "place on the whole drawing where the power is "
                    "alternating current."
                ),
                plain=(
                    "The utility feed is live: alternating current at "
                    "medium voltage, 13.8 kV in NVIDIA's example. Today "
                    "that AC would continue through a transformer, an "
                    "uninterruptible power supply and the row to power "
                    "supplies in each rack. Here it goes no further than "
                    "the building's edge. Nothing downstream is energised "
                    "yet."
                ),
                standard=(
                    "The utility feed is live at medium voltage; NVIDIA's "
                    "example is 13.8 kV AC. In the conventional path NVIDIA "
                    "describes, this would be transformed to 415 V AC, "
                    "pass through a UPS (an uninterruptible power supply, "
                    "which rectifies and then inverts it again), run "
                    "through the hall, and be rectified a second time by "
                    "power shelves in each rack. In the 800 V design the "
                    "AC ends here, at the perimeter. Nothing downstream is "
                    "energised and no power flows."
                ),
                technical=(
                    "MV AC present (13.8 kV in NVIDIA's example). The "
                    "conventional path would go transformer to 415 V AC, "
                    "double-conversion UPS, AC busway, in-rack PSU "
                    "shelves. Here AC terminates at the perimeter. "
                    "Downstream dark, 0 W."
                ),
                expert="13.8 kV AC at the perimeter. AC ends here. 0 W.",
            ),
            active=["grid"],
            busbar_watts=0,
            elapsed=60,
            bus_live=False,
        ),
        _state(
            step=2,
            phase="rectify",
            label="One conversion: AC becomes 800 V DC in the facility",
            description=L(
                novice=(
                    "The rectifier starts. A rectifier turns alternating "
                    "current into direct current, which flows one way "
                    "only. This is the single time on the whole path that "
                    "this happens, and it happens out in the building, in "
                    "large industrial equipment, not inside the rack. In "
                    "today's design the same job is done by shelves of "
                    "power supplies inside every rack, after the power has "
                    "already been converted twice by the battery backup "
                    "system. The rectifier's output is not connected to "
                    "the row yet. First the wiring has to be checked."
                ),
                plain=(
                    "The rectifier starts and makes 800 V DC. It is the "
                    "only AC-to-DC conversion on the path and it sits in "
                    "the facility. NVIDIA describes industrial rectifiers "
                    "at the perimeter and is also studying solid-state "
                    "transformers for the job. In the 2026 first step, "
                    "this conversion is done by an 800 V power rack "
                    "standing in the row of an ordinary AC building. "
                    "Either way it is outside the compute rack. The output "
                    "is not yet connected to the busway."
                ),
                standard=(
                    "The rectifier starts and produces 800 V DC at its "
                    "output. This is the one AC-to-DC conversion on the "
                    "path, and its zone is the facility: NVIDIA describes "
                    "converting 13.8 kV AC to 800 V DC at the perimeter "
                    "with industrial-grade rectifiers, and says it is "
                    "weighing transformer-based and solid-state "
                    "transformer designs. The staged rollout matters "
                    "here. NVIDIA's first step, an MGX-compatible 800 V power rack "
                    "that its white paper says enters production in the third "
                    "quarter of 2026, does this conversion in the row of an "
                    "existing AC building; the perimeter version is the later, "
                    "native design. In both, the compute rack receives DC, "
                    "though at the first step it still steps that DC down to 54 "
                    "V in a shelf of its own. The "
                    "rectifier's output contactor is still open."
                ),
                technical=(
                    "Rectifier up, 800 VDC at its terminals, output "
                    "contactor open. The only acdc stage, zone facility "
                    "(perimeter rectifier or SST in the native design; an "
                    "in-row 800 V power rack in the 2H 2026 hybrid step). "
                    "Ledger efficiency 98.5% is illustrative, set at NVIDIA's "
                    "white-paper figure for MV rectifiers and SSTs (98.5% or "
                    "better); the OCP SST specification v0.3 asks for at least "
                    "98%."
                ),
                expert=(
                    "Rectifier up; one AC/DC, facility zone. Contactor "
                    "open. 98.5% illustrative."
                ),
            ),
            active=["grid", "rectifier"],
            busbar_watts=0,
            elapsed=180,
            bus_live=False,
        ),
        _state(
            step=3,
            phase="protect",
            label="Insulation check and precharge: the long stage",
            description=L(
                novice=(
                    "This is the slowest step, and it is the price of the "
                    "idea. 800 volts of direct current is harder to make "
                    "safe than the alternating current in a building. "
                    "Alternating current drops to zero many times a "
                    "second, and a switch can use one of those moments to "
                    "break the circuit cleanly. Direct current never "
                    "drops to zero, so if something goes wrong, an "
                    "electric arc can keep burning. So before the bar "
                    "over the racks is made live, the system checks that "
                    "nothing is leaking current to the metal frame, then "
                    "raises the voltage gently instead of all at once, "
                    "and only then closes the main switch. NVIDIA says this area still needs new inventions, and it "
                    "has not published the order of these steps. The order "
                    "shown here follows an outline in an Open Compute Project "
                    "paper from September 2026, and the timings are this twin's "
                    "own."
                ),
                plain=(
                    "The long stage. Direct current has no zero crossing, "
                    "the moment many times a second when AC falls to zero "
                    "and a breaker can put out its arc, so an 800 V DC "
                    "bus is harder to protect. Before the busway goes "
                    "live, insulation is measured between each conductor "
                    "and earth, the bus is charged slowly through a "
                    "resistor so the capacitors downstream do not draw a "
                    "surge, and then the contactor closes. NVIDIA names overcurrent protection and fault detection as "
                    "areas still needing innovation, and publishes no bring-up "
                    "sequence. This one follows the outline in the Open Compute "
                    "Project's DC white paper (version 1.1.0, September 2026), "
                    "with this twin's own timings."
                ),
                standard=(
                    "The longest stage, and the honest cost of high-voltage "
                    "DC. AC crosses zero twice a cycle, which helps a "
                    "breaker extinguish its arc; DC never does, so an 800 "
                    "V DC fault has to be interrupted by devices built for "
                    "it. Before the bus goes live, the protection block "
                    "measures insulation resistance from each conductor to "
                    "earth, precharges the bus through a resistor so the "
                    "downstream capacitance does not draw an inrush, and "
                    "then closes the main contactor. The busway reads 800 "
                    "V at the end of this step and no load is connected. "
                    "NVIDIA's May 2025 post says innovation is still required "
                    "for overcurrent protection and names safety, standards and "
                    "workforce training as open challenges. Its 2026 white "
                    "paper recommends insulation monitoring on the facility "
                    "bus, expects moulded-case circuit breakers (MCCBs) in the "
                    "first systems and solid-state circuit breakers later, and "
                    "has not yet chosen an earthing scheme. NVIDIA has "
                    "published no bus bring-up procedure. The order here "
                    "(insulation healthy, precharge under a current limit, then "
                    "close) matches the outline in the Open Compute Project's "
                    "LVDC white paper, version 1.1.0 of September 2026; the "
                    "durations are this twin's own."
                ),
                technical=(
                    "Max dwell. No current zero in DC, so fault "
                    "interruption needs DC-rated devices (NVIDIA's 2026 white paper: MCCBs first, SSCBs long term, "
                    "IMD on the facility bus, RCM at the rack tap, earthing "
                    "scheme still under evaluation). "
                    "Modelled sequence: insulation resistance to earth on "
                    "both poles, resistive precharge, close main "
                    "contactor. busVolts 0 to 800, insulationVerified true, 0 W. Order per "
                    "OCP LVDC white paper v1.1.0, section 10.6.5; no NVIDIA "
                    "procedure is published and the durations are the twin's."
                ),
                expert=(
                    "Insulation check, precharge, close. Bus at 800 V, no "
                    "load. Longest stage; DC protection is the open "
                    "problem."
                ),
            ),
            active=["grid", "rectifier", "protection", "busway"],
            busbar_watts=0,
            elapsed=900,
            bus_live=True,
            cost=8,
        ),
        _state(
            step=4,
            phase="busway",
            label="800 V DC on the row busway, storage on the bus",
            description=L(
                novice=(
                    "The bar that runs over the row of racks is now live "
                    "at 800 volts, and the energy storage connects to it. "
                    "AI chips change how much power they use very "
                    "quickly, from about a third to full in less than a "
                    "second, and the storage smooths those jumps so the "
                    "grid sees a steady draw. Because the bar already "
                    "carries direct current, and batteries and capacitors "
                    "store direct current, the storage can connect "
                    "without converting anything to alternating current "
                    "and back. In today's design the backup system does "
                    "exactly that double conversion, all the time, for "
                    "every watt."
                ),
                plain=(
                    "The row busway is live at 800 V and energy storage "
                    "joins it. A training job swings a rack between about "
                    "30% and 100% of its power in under a second, and "
                    "storage absorbs that. On a DC bus, capacitors and "
                    "batteries connect without an inverter, so this path "
                    "has no double-conversion UPS. The 54 V path's UPS "
                    "rectifies and inverts every watt, and both of those "
                    "show as rows in its ledger."
                ),
                standard=(
                    "The busway carries 800 V DC along the row and energy "
                    "storage attaches to it directly. NVIDIA's October 2025 white paper describes rack power "
                    "swinging between an idle of roughly 30% and 100% of full "
                    "load, and a layered answer: electrolytic capacitors near "
                    "the rack for anything under a tenth of a second, a mix of "
                    "technologies from there to about ten seconds, and "
                    "batteries beyond. It puts the large battery systems at the "
                    "utility connection; this map draws one storage block on "
                    "the row bus. Storage on a DC bus needs no "
                    "inverter, which is why this path has no "
                    "double-conversion UPS; the 54 V ledger carries a UPS "
                    "rectifier and a UPS inverter as two conversions. For "
                    "this stretch NVIDIA's claims compare 800 V DC with a "
                    "415 V AC busway: 85% more power through the same "
                    "conductor and 45% less copper. Those are NVIDIA's "
                    "figures and this twin does not recompute them."
                ),
                technical=(
                    "Busway at 800 VDC, DC-coupled storage attached "
                    "(NVIDIA white paper, Oct 2025: electrolytic capacitors "
                    "<100 ms, mixed technologies 100 ms to 10 s, batteries "
                    "beyond; idle ~30% to 100%). No double-conversion UPS on this "
                    "path; the 54 V ledger has ups-rectifier and "
                    "ups-inverter rows. NVIDIA's busway claims (85% more "
                    "power per conductor, 45% less copper) are against "
                    "415 VAC, not 54 V. Still 0 W."
                ),
                expert=(
                    "Busway live, storage DC-coupled, no UPS double "
                    "conversion. NVIDIA's 85%/45% busway claims are vs "
                    "415 VAC."
                ),
            ),
            active=_FACILITY + _ROW,
            busbar_watts=0,
            elapsed=960,
            bus_live=True,
        ),
        _state(
            step=5,
            phase="rack",
            label="Two conductors into the rack, and no power shelf",
            description=L(
                novice=(
                    "Power reaches the rack, on two conductors, still as "
                    "800 volt direct current. Inside, a thin copper bar "
                    "carries it up to the shelves of chips. Now look at "
                    "the dashed box at the bottom of the rack. In a rack "
                    "today that space, and a lot more, is full of power "
                    "supplies that turn alternating current into direct "
                    "current. NVIDIA says that for a rack this powerful "
                    "those supplies would take up to 64 units of rack "
                    "height, which is more than the whole rack. Here "
                    "there are none. The counter for AC-to-DC conversions "
                    "inside the rack reads 0, and it reads 0 because the "
                    "list of this design's stages has no such stage in "
                    "the rack. The same count for the 54 volt design "
                    "reads 1."
                ),
                plain=(
                    "The rack's two-conductor feed is live and the "
                    "in-rack busbar is at 800 V. There is no power supply "
                    "shelf: the rack receives DC and never sees AC. "
                    "NVIDIA says the shelves for a megawatt rack at 54 V "
                    "would take up to 64 U, leaving no room for compute. "
                    "The counter of AC-to-DC conversions in the rack is "
                    "counted from the design's stage list: 0 here, 1 in "
                    "the 54 V counterfactual, whose power shelves are the "
                    "dashed block."
                ),
                standard=(
                    "The rack's two-conductor 800 V feed is live and the "
                    "in-rack busbar is energised. This is where the "
                    "design's absence shows. NVIDIA's post says today's "
                    "NVL72 racks use up to eight power shelves, and that "
                    "at megawatt scale the shelves for a Kyber-class rack "
                    "would take up to 64 U, leaving no room for compute. "
                    "Here the rack does DC-to-DC conversion only. The hero "
                    "counter, AC-to-DC conversions inside the rack, is "
                    "counted from the stage table (stages of kind acdc in "
                    "zone rack): 0 for this path and 1 for the 54 V "
                    "counterfactual, whose power shelves are the dashed "
                    "block at the bottom of the rack. No load is "
                    "connected yet, so the busbar carries no current."
                ),
                technical=(
                    "Rack feed and busbar at 800 VDC, 0 A. "
                    "inRackAcDcConversions = count(kind acdc, zone rack) "
                    "= 0; cf = 1 (psu-shelf, drawn as ghost-shelf). "
                    "NVIDIA: up to eight shelves in NVL72 today, up to "
                    "64 U of shelves at MW scale on 54 V."
                ),
                expert=(
                    "Feed and busbar live, 0 A. In-rack AC/DC: 0 (cf 1). "
                    "No shelves."
                ),
            ),
            active=_FACILITY + _ROW + _RACK_IN,
            busbar_watts=0,
            elapsed=1020,
            bus_live=True,
        ),
        _state(
            step=6,
            phase="stepdown",
            label="64 to 1 beside the load, at light load",
            description=L(
                novice=(
                    "The chips wake up and idle, drawing about 300,000 "
                    "watts. They cannot use 800 volts; they run on less "
                    "than one volt. So right beside them a converter "
                    "divides the voltage by 64, giving about 12 volts, "
                    "and a final small regulator at each chip takes it "
                    "the rest of the way. Dividing the voltage by 64 "
                    "multiplies the current by 64, so the huge currents "
                    "do exist, but only for the last few centimetres, "
                    "not for the height of the rack. At this light load "
                    "the bar carries 375 amps. The same power at 54 "
                    "volts would already be about 5,556 amps."
                ),
                plain=(
                    "The GPUs come up at light load, 300 kW on the "
                    "busbar. A 64:1 DC/DC converter beside them steps "
                    "800 V down to about 12 V, and a regulator at each "
                    "chip does the rest. The large currents appear only "
                    "after this converter, over a very short distance. "
                    "The busbar carries 375 A; at 54 V the same power "
                    "would be about 5,556 A."
                ),
                standard=(
                    "The GPUs come up at light load: 300 kW entering the "
                    "busbar, the idle level NVIDIA's white paper gives. That paper "
                    "describes a 64:1 LLC converter (a resonant DC/DC design "
                    "with a fixed ratio) with a matrix transformer, taking 800 "
                    "V to 12 V in one stage, and claims one more point of "
                    "efficiency than stepping through 50 V. SemiAnalysis "
                    "reported in May 2026 that Kyber's on-blade module converts "
                    "to about 50 V instead; this twin follows NVIDIA's papers. "
                    "A regulator at each chip then makes the core "
                    "voltage. The placement is the point: the ratio "
                    "multiplies the current by 64, so the kiloamps exist "
                    "only between this converter and the silicon. The "
                    "busbar carries 375 A at this load; the 54 V busbar "
                    "would carry about 5,556 A. The 97.5% and 92% stage "
                    "efficiencies in the ledger are illustrative."
                ),
                technical=(
                    "300 kW at the busbar (white-paper idle fraction ~30%). "
                    "64:1 LLC with matrix transformer to 12 V at the load "
                    "(NVIDIA white paper: +1% efficiency and 26% less area than "
                    "a 50 V multistage path; SemiAnalysis reports ~50 V "
                    "on-blade for Kyber), then VRM. "
                    "busbarAmps 375.0 vs cf 5,555.6. Ledger closes at "
                    "part load with busbar I²R at fixed conductor size. "
                    "Stage efficiencies illustrative."
                ),
                expert=(
                    "300 kW. 64:1 to ~12 V at the load, then VRM. 375 A "
                    "vs ~5.6 kA."
                ),
            ),
            active=_FACILITY + _ROW + _RACK_IN + _LOAD_SIDE,
            busbar_watts=IDLE_BUSBAR_WATTS,
            elapsed=1200,
            bus_live=True,
            cost=2,
        ),
        _state(
            step=7,
            phase="load",
            label="One megawatt on the busbar: 1,250 A, not 18,519 A",
            description=L(
                novice=(
                    "A training job starts and the rack goes to full "
                    "power: one million watts entering the copper bar. "
                    "This is the step the twin exists for. Power is "
                    "voltage times current. At 800 volts, a million watts "
                    "is 1,250 amps. At 54 volts, the same million watts "
                    "is about 18,519 amps, nearly fifteen times as much. "
                    "Copper can only carry so much current for its "
                    "thickness, so fifteen times the current needs "
                    "fifteen times the copper. In this model the bars for "
                    "the 800 volt rack weigh about 15 kilograms, and the "
                    "bars for the 54 volt rack would weigh about 221, "
                    "close to the 200 kilograms NVIDIA gives. That is the "
                    "dashed bar on the drawing, shown at its true "
                    "relative width. The thin line beside it is the real "
                    "one."
                ),
                plain=(
                    "Full load: one megawatt enters the busbar. Current "
                    "is power over voltage, so at 800 V it is 1,250 A and "
                    "at 54 V it would be about 18,519 A, a ratio of "
                    "800/54 or about 14.8. At the same current density "
                    "the copper scales the same way: about 417 square "
                    "millimetres per conductor against about 6,173, and "
                    "about 15 kg of busbar against about 221 kg in this "
                    "twin's illustrative sizing. NVIDIA's own figure for "
                    "the 54 V case is up to 200 kg per megawatt rack. "
                    "The dashed busbar is drawn at that 14.8 ratio."
                ),
                standard=(
                    "A job takes the rack to full load: one megawatt "
                    "entering the busbar. This is the step the twin "
                    "exists for, and it is one line of arithmetic, "
                    "I = P/V. At 800 V the busbar carries 1,250 A. The "
                    "same megawatt at 54 V is about 18,519 A, 800/54 or "
                    "about 14.8 times as much. Sized at the same current "
                    "density (an illustrative 3 A per square millimetre), "
                    "each conductor is about 417 square millimetres "
                    "against about 6,173, and a two-metre busbar pair is "
                    "about 15 kg of copper against about 221 kg. NVIDIA's "
                    "claim for the 54 V case is up to 200 kg per 1 MW "
                    "rack and up to 200,000 kg per gigawatt; this twin's "
                    "figure lands near it but is its own arithmetic. "
                    "Resistive loss in the busbar follows the same ratio: "
                    "about 258 W here against about 3.8 kW at 54 V. The "
                    "megawatt is the same in both columns. Only the "
                    "voltage changed."
                ),
                technical=(
                    "1 MW at the busbar. busbarAmps = P/V = 1,250.0; cf "
                    "18,518.5; ratio 800/54. At 3 A/mm² (illustrative): "
                    "416.7 vs 6,172.8 mm² per conductor; 2 m pair 14.9 "
                    "vs 221.2 kg (NVIDIA claims up to 200 kg per 1 MW "
                    "rack at 54 V). Busbar I²R 258 W vs 3,822 W. "
                    "inRackAcDcConversions 0 vs 1."
                ),
                expert=(
                    "1 MW: 1,250 A vs 18,519 A (800/54). Copper 14.9 vs "
                    "221.2 kg, illustrative sizing. Busbar loss 258 W vs "
                    "3.8 kW."
                ),
            ),
            active=_FACILITY + _ROW + _RACK_IN + _LOAD_SIDE,
            busbar_watts=RATED_BUSBAR_WATTS,
            elapsed=1500,
            bus_live=True,
            cost=3,
        ),
        _state(
            step=8,
            phase="steady",
            label="Steady state: both ledgers close",
            description=L(
                novice=(
                    "An hour later the rack is still at full power, and "
                    "the accounts can be read end to end. Every stage on "
                    "the path loses a little power as heat. Add up what "
                    "reaches the chips and what every stage lost, and "
                    "you get exactly what was taken from the grid, to "
                    "the watt, in both designs. In this model the 800 "
                    "volt path takes about 1.020 million watts from the "
                    "grid and the 54 volt path about 1.069 million for "
                    "the same megawatt at the rack, because the 54 volt "
                    "path has five conversions and this one has three. "
                    "Those loss figures are illustrative: this twin "
                    "chose them, and they sit inside NVIDIA's claim of "
                    "up to 5% better efficiency without proving it. And "
                    "remember the status: this is an announced design. "
                    "NVIDIA planned it for the Kyber rack in 2027, and "
                    "reports in 2026 said Kyber had slipped to 2028."
                ),
                plain=(
                    "At steady full load both ledgers close exactly: grid "
                    "power equals power delivered to the silicon plus the "
                    "sum of each stage's loss. With this twin's "
                    "illustrative efficiencies, the 800 V path draws "
                    "about 1,020 kW from the grid for the megawatt and "
                    "the 54 V path about 1,069 kW, 87.9% against 83.6% "
                    "end to end. NVIDIA claims up to 5% better "
                    "end-to-end efficiency; these numbers were chosen to "
                    "sit inside that claim and do not verify it. Three "
                    "conversions against five, none of them AC-to-DC in "
                    "the rack. Announced, not in volume service."
                ),
                standard=(
                    "At steady full load, both ledgers close with no "
                    "tolerance: every row is in = out + loss in whole "
                    "watts, each row's output is the next row's input, "
                    "and grid power equals delivered power plus the sum "
                    "of the losses. With the illustrative stage "
                    "efficiencies, the 800 V path draws 1,020,331 W from "
                    "the grid for the megawatt at the busbar and the "
                    "54 V path 1,068,818 W: 87.9% against 83.6% from "
                    "grid to silicon. NVIDIA's claim is up to 5% better "
                    "end-to-end efficiency than 54 V systems; the "
                    "efficiencies here were chosen to land inside that "
                    "claim, so the 4.3-point gap illustrates it and does "
                    "not test it. What the ledger does establish is "
                    "structure: three conversions against five, and no "
                    "AC-to-DC conversion in the rack against one. The "
                    "architecture is announced. NVIDIA dated full-scale "
                    "production to Kyber in 2027, the 800 V power rack "
                    "step to the second half of 2026, and July 2026 "
                    "reports put Kyber in 2028."
                ),
                technical=(
                    "Steady 1 MW. Both ledgers: in == out + loss per "
                    "row, row continuity, grid == delivered + sum(loss), "
                    "integer watts. Grid 1,020,331 vs 1,068,818 W; "
                    "delivered 896,768 vs 893,571 W; 87.9% vs 83.6% "
                    "(illustrative efficiencies, chosen inside NVIDIA's "
                    "'up to 5%' claim). Conversions 3 vs 5; in-rack "
                    "AC/DC 0 vs 1. Announced; Kyber 2027 per NVIDIA, "
                    "2028 per reports."
                ),
                expert=(
                    "Ledgers close exactly. 87.9% vs 83.6% illustrative. "
                    "3 vs 5 conversions, in-rack AC/DC 0 vs 1. "
                    "Announced product."
                ),
            ),
            active=_FACILITY + _ROW + _RACK_IN + _LOAD_SIDE,
            busbar_watts=RATED_BUSBAR_WATTS,
            elapsed=5100,
            bus_live=True,
        ),
    ]


# --- a learner's scenario (future_enhancements/27) ---------------------------
#
# Everything above plays one fixed path. The functions below run the same
# ``ledger`` on a voltage, a set of stage efficiencies and a busbar power the
# reader chose (``models.Scenario``), on the default trace's own phases,
# instants and lit regions. The prose is keyed to the phase, never to a
# number: every figure the reader sees is a field of the step, so the words
# stay true whatever was configured. ``simulate()`` and its trace are
# untouched.

from .models import RunState, RunSummary, Scenario  # noqa: E402

#: The share of the scenario's busbar power applied at the ``stepdown``
#: phase, in percent: the default trace's own light-load step.
LIGHT_LOAD_PERCENT = 100 * IDLE_BUSBAR_WATTS // RATED_BUSBAR_WATTS

_DEFAULT_PERMILLE = {s.id: s.eff_permille for s in STAGES_800}
_UPSTREAM = ("mv-rectifier", "dc-busway")
_DOWNSTREAM = ("dcdc-64", "vrm")


def scenario_permille(sc: Scenario) -> dict[str, int]:
    return {
        "mv-rectifier": sc.rectifier_permille,
        "dc-busway": sc.busway_permille,
        "dcdc-64": sc.dcdc_permille,
        "vrm": sc.vrm_permille,
    }


def scenario_stages(sc: Scenario) -> tuple[Stage, ...]:
    """The 800 V path's stage table at the scenario's voltage and stage
    efficiencies. Same stages, same order, same pinned busbar."""
    eff = scenario_permille(sc)
    bus = f"{sc.bus_volts} V DC"
    labels = {
        "mv-rectifier": ("13.8 kV AC", bus),
        "dc-busway": (bus, bus),
        "rack-busbar": (bus, bus),
        "dcdc-64": (bus, "12 V DC"),
    }
    out = []
    for s in STAGES_800:
        frm, to = labels.get(s.id, (s.from_label, s.to_label))
        out.append(s._replace(
            label=(
                "DC/DC at the load"
                if s.id == "dcdc-64" and sc.bus_volts != BUS_VOLTS else s.label
            ),
            from_label=frm,
            to_label=to,
            eff_permille=eff.get(s.id, s.eff_permille),
        ))
    return tuple(out)


def scenario_ledger(sc: Scenario, busbar_watts: int | None = None) -> list[LedgerRow]:
    watts = sc.busbar_watts if busbar_watts is None else busbar_watts
    return ledger(watts, scenario_stages(sc), sc.bus_volts)


def points_spent(sc: Scenario, stage_ids: tuple[str, ...] | None = None) -> int:
    """Parts per thousand added above the default path's efficiencies. A
    stage set below its default earns nothing back."""
    eff = scenario_permille(sc)
    return sum(
        max(0, eff[i] - _DEFAULT_PERMILLE[i])
        for i in (stage_ids or tuple(eff))
    )


def scenario_summary(sc: Scenario) -> RunSummary:
    rows = scenario_ledger(sc)
    grid, delivered = rows[0].in_watts, rows[-1].out_watts
    loss = sum(r.loss_watts for r in rows)
    return RunSummary(
        bus_volts=sc.bus_volts,
        busbar_watts=sc.busbar_watts,
        grid_watts=grid,
        delivered_watts=delivered,
        loss_watts=loss,
        busbar_loss_watts=next(r.loss_watts for r in rows if r.id == "rack-busbar"),
        ledger_gap_watts=grid - delivered - loss,
        busbar_amps=round(busbar_amps(sc.busbar_watts, sc.bus_volts), 1),
        conductor_mm2=round(conductor_mm2(sc.bus_volts), 1),
        busbar_copper_kg=round(busbar_copper_kg(sc.bus_volts), 1),
        end_to_end_percent=round(100 * delivered / grid, 2) if grid else 0.0,
        points_spent=points_spent(sc),
        upstream_points=points_spent(sc, _UPSTREAM),
        downstream_points=points_spent(sc, _DOWNSTREAM),
    )


def scenario_arithmetic(sc: Scenario) -> Arithmetic:
    """The run's totals beside the 54 V path's at the same busbar power."""
    rows = scenario_ledger(sc)
    cf = ledger(sc.busbar_watts, STAGES_54, CF_BUS_VOLTS)

    def pct(r: list[LedgerRow]) -> float:
        return round(100 * r[-1].out_watts / r[0].in_watts, 1) if r[0].in_watts else 0.0

    return Arithmetic(
        rated_busbar_watts=RATED_BUSBAR_WATTS,
        bus_volts=sc.bus_volts,
        cf_bus_volts=CF_BUS_VOLTS,
        current_density_a_per_mm2=CURRENT_DENSITY_A_PER_MM2,
        busbar_length_m=BUSBAR_LENGTH_M,
        grid_watts=rows[0].in_watts,
        cf_grid_watts=cf[0].in_watts,
        delivered_watts=rows[-1].out_watts,
        cf_delivered_watts=cf[-1].out_watts,
        end_to_end_percent=pct(rows),
        cf_end_to_end_percent=pct(cf),
    )


# One label and one description per phase. No numbers: the counters carry them.
_RUN_STEPS: dict[str, tuple[str, str]] = {
    "off": (
        "De-energised: your path, no power yet",
        L(
            standard=(
                "Nothing is energised. The path on the map is the one you "
                "configured: your distribution voltage and your stage "
                "efficiencies. The conductor figures in the telemetry are "
                "already set, because the busbar is sized for the rack's "
                "rated power at the voltage you chose."
            ),
            novice=(
                "Nothing is switched on yet. The map shows the route the "
                "electricity will take, from the grid on the left to the "
                "chips on the right, using the voltage and the settings "
                "you picked. One thing is already decided before any "
                "power flows: how thick the copper bars in the rack must "
                "be. That depends only on the voltage you chose and the "
                "most power the rack is built for."
            ),
            expert="Off. Conductor sizing is already fixed by your voltage and the rated power.",
        ),
    ),
    "grid": (
        "Medium-voltage AC at the perimeter",
        L(
            standard=(
                "Grid power is present at the edge of the facility as "
                "medium-voltage alternating current. Nothing downstream "
                "is live, and no stage has lost anything yet."
            ),
            novice=(
                "Electricity from the grid has reached the edge of the "
                "building. It is alternating current at a high voltage, "
                "the kind the utility delivers. Nothing past that point "
                "is live yet, so nothing has been lost along the way."
            ),
            expert="MV AC present at the perimeter. Downstream dead.",
        ),
    ),
    "rectify": (
        "The one AC-to-DC conversion, in the facility",
        L(
            standard=(
                "The perimeter rectifier is running. It is the only "
                "AC-to-DC conversion on this path, and its efficiency is "
                "one of your inputs. It sits before the rack busbar, so "
                "it decides how much the grid must supply, not how much "
                "the chips receive."
            ),
            novice=(
                "A machine at the edge of the building, the rectifier, "
                "turns the grid's alternating current into direct "
                "current. This is the only place on this route where "
                "that happens. You set how efficient it is. Because it "
                "comes before the rack, a better rectifier means less "
                "power has to be bought from the grid. It does not change "
                "what the chips get."
            ),
            expert="Rectifier up: the sole AC/DC stage. Upstream of the pin, so it moves grid draw only.",
        ),
    ),
    "protect": (
        "Insulation check and precharge",
        L(
            standard=(
                "Before the bus is energised its insulation is checked "
                "and it is brought up to voltage gently. This is the long "
                "stage of the sequence, at any voltage. No load is "
                "connected."
            ),
            novice=(
                "Before the direct current is let onto the main line, "
                "the system checks that nothing is leaking to ground and "
                "then raises the voltage slowly instead of all at once. "
                "This careful step takes longer than any other, whatever "
                "voltage you chose. No chips are drawing power yet."
            ),
            expert="IMD check and precharge. Long stage, no load.",
        ),
    ),
    "busway": (
        "Your voltage on the row busway",
        L(
            standard=(
                "The row busway is live at the distribution voltage you "
                "set, with energy storage attached directly to the bus. "
                "The bus voltage in the telemetry is your input."
            ),
            novice=(
                "The line that runs along the row of racks is now live "
                "at the voltage you chose, and the energy storage is "
                "connected straight to it. The telemetry shows that "
                "voltage. It is the number you typed in."
            ),
            expert="Busway live at your voltage, storage on the bus.",
        ),
    ),
    "rack": (
        "Two conductors into the rack",
        L(
            standard=(
                "The rack feed and the rack busbar are live and carry no "
                "load yet. Compare the conductor cross-section and the "
                "copper with the dashed column for the lower-voltage "
                "path: both scale with the current the busbar is sized "
                "for."
            ),
            novice=(
                "Power has reached the copper bars inside the rack, but "
                "the chips are not drawing any yet. Look at how thick "
                "those bars have to be and how much copper they hold, "
                "and compare that with the second column, which is the "
                "lower-voltage design. The lower the voltage, the more "
                "current the same power needs, and the more copper it "
                "takes to carry it."
            ),
            expert="Rack busbar live, unloaded. Area and copper scale with rated current.",
        ),
    ),
    "stepdown": (
        "Stepping down beside the load, at light load",
        L(
            standard=(
                "The converters beside the load are running and the rack "
                "draws a fraction of the power you set. The busbar's own "
                "loss falls with the square of the current, so at light "
                "load it is a much smaller share than it will be at full "
                "load."
            ),
            novice=(
                "The converters next to the chips are now working, and "
                "the rack is drawing a part of the power you asked for. "
                "The copper bars waste a little power as heat. That "
                "waste grows much faster than the current does, so at "
                "this light load it is tiny compared with what it will "
                "be when the rack is working flat out."
            ),
            expert="Light load. Busbar I²R is down by the square of the load fraction.",
        ),
    ),
    "load": (
        "Your full load on the busbar",
        L(
            standard=(
                "The busbar carries the full power you set. Read the "
                "busbar current against the bus voltage: current is "
                "power divided by voltage. The stages after the busbar "
                "decide how much of that power reaches the silicon, and "
                "the stages before it decide what the grid supplies."
            ),
            novice=(
                "The rack is now drawing all the power you set. Look at "
                "the current in the copper bars and at the voltage. The "
                "current is the power divided by the voltage, so a "
                "higher voltage means fewer amps for the same work. What "
                "the chips finally receive depends on the converters "
                "after the bars. What has to be bought from the grid "
                "depends on the equipment before them."
            ),
            expert="Full load. I = P/V. Downstream stages set delivered; upstream set grid draw.",
        ),
    ),
    "steady": (
        "Steady state: the ledger closes",
        L(
            standard=(
                "The path is in steady state. Grid power equals delivered "
                "power plus the loss of every stage, exactly, and the "
                "ledger table lists each stage's share. Every efficiency "
                "is illustrative."
            ),
            novice=(
                "Everything has settled. The power taken from the grid "
                "equals the power that reaches the chips plus the power "
                "each stage wasted as heat, with nothing left over. The "
                "table under the map shows how much each stage took. "
                "The efficiency figures are examples, not measurements."
            ),
            expert="Steady. grid = delivered + Σ loss, exact. Illustrative efficiencies.",
        ),
    ),
}

#: Busbar power per phase as a share of the scenario's, in percent.
_RUN_LOAD_PERCENT = {"stepdown": LIGHT_LOAD_PERCENT, "load": 100, "steady": 100}


def simulate_scenario(sc: Scenario) -> list[RunState]:
    """A learner's scenario on the default trace's phases, instants and lit
    regions. Pure and deterministic."""
    stages = scenario_stages(sc)
    states: list[RunState] = []
    for base in simulate():
        label, description = _RUN_STEPS[base.phase]
        watts = sc.busbar_watts * _RUN_LOAD_PERCENT.get(base.phase, 0) // 100
        rows = ledger(watts, stages, sc.bus_volts)
        cf = ledger(watts, STAGES_54, CF_BUS_VOLTS)
        states.append(RunState(
            step=base.step,
            phase=base.phase,
            label=label,
            description=description,
            active_regions=base.active_regions,
            bus_volts=sc.bus_volts if base.bus_volts else 0,
            insulation_verified=base.insulation_verified,
            busbar_watts=watts,
            grid_watts=rows[0].in_watts,
            delivered_watts=rows[-1].out_watts,
            loss_watts=sum(r.loss_watts for r in rows),
            busbar_amps=round(busbar_amps(watts, sc.bus_volts), 1),
            conversion_stages=conversion_stages(stages),
            in_rack_ac_dc_conversions=in_rack_ac_dc_conversions(stages),
            conductor_mm2=round(conductor_mm2(sc.bus_volts), 1),
            busbar_copper_kg=round(busbar_copper_kg(sc.bus_volts), 1),
            cf_grid_watts=cf[0].in_watts,
            cf_loss_watts=sum(r.loss_watts for r in cf),
            cf_busbar_amps=round(busbar_amps(watts, CF_BUS_VOLTS), 1),
            cf_conversion_stages=conversion_stages(STAGES_54),
            cf_in_rack_ac_dc_conversions=in_rack_ac_dc_conversions(STAGES_54),
            cf_conductor_mm2=round(conductor_mm2(CF_BUS_VOLTS), 1),
            cf_busbar_copper_kg=round(busbar_copper_kg(CF_BUS_VOLTS), 1),
            elapsed_seconds=base.elapsed_seconds,
            cycle_cost=base.cycle_cost,
        ))
    return states
