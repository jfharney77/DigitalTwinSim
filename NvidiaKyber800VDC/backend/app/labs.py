"""Graded labs for the 800 VDC / Kyber twin (``docs/LAB_PATTERN.md``,
``future_enhancements/27``).

The trace page plays one fixed path. A lab states a goal and leaves the path
to the reader: set the distribution voltage, the stage efficiencies and the
rack's power, the engine's own ledger runs them, and ``grade_scenario``
scores the result.

Pure module, same rule as ``engine.py``: no FastAPI, no IO, no clock, no
randomness (AST-checked in ``tests/test_labs.py``).

* ``measure()`` turns one run into named numbers. The work is the power
  delivered to the silicon in steady state, which is zero for a rack that
  draws nothing. It is a power, so it is already a rate.
* ``LABS``: three labs of rising difficulty. Every criterion cites an entry
  of ``presets.EXPLAINS`` and carries its equation verbatim.
* ``REFERENCE_SOLUTIONS`` / ``GAMING_ATTEMPTS`` stay server-side.

The efficiency "points" a lab lets the reader spend are a rule of the
exercise, not a price list: this twin has no cost model for a better
converter, and says so.
"""

from __future__ import annotations

from twinkit.labs import Criterion, Lab, LabGoal, LabResult, Objective, grade

from .engine import scenario_summary, simulate_scenario
from .leveling import L
from .models import RunState, RunSummary, Scenario
from .presets import EXPLAINS

_EQ = {e.id: e.equation for e in EXPLAINS}


# --- measurement -------------------------------------------------------------

def measure(
    scenario: Scenario, trace: list[RunState], summary: RunSummary
) -> dict[str, float]:
    """One run as named numbers. Keys are the wire names criteria refer to.

    Power, current and copper come from the last step of the trace (steady
    state); the points spent and the ledger's remainder from the summary.
    """
    last = trace[-1]
    kw = lambda w: round(w / 1000, 3)  # noqa: E731
    return {
        "deliveredKw": kw(last.delivered_watts),
        "gridKw": kw(last.grid_watts),
        "lossKw": kw(last.loss_watts),
        "busbarKw": kw(last.busbar_watts),
        "busVolts": float(last.bus_volts),
        "busbarAmps": float(last.busbar_amps),
        "conductorMm2": float(last.conductor_mm2),
        "copperKg": float(last.busbar_copper_kg),
        "inRackAcDcConversions": float(last.in_rack_ac_dc_conversions),
        "endToEndPercent": float(summary.end_to_end_percent),
        "busbarLossKw": kw(summary.busbar_loss_watts),
        "ledgerGapWatts": float(
            last.grid_watts - last.delivered_watts - last.loss_watts
        ),
        "pointsSpent": float(summary.points_spent),
        "upstreamPoints": float(summary.upstream_points),
        "downstreamPoints": float(summary.downstream_points),
    }


# --- criteria shared between labs ---------------------------------------------

def _work(floor_kw: float) -> Criterion:
    return Criterion(
        id="work", label="Delivered work: power reaching the GPUs",
        metric="deliveredKw", op=">=", threshold=floor_kw, unit="kW", weight=2.0,
        guards_work=True, explain_id="delivered-power",
        equation=_EQ["delivered-power"],
        why=L(
            standard=(
                "The work is the power that reaches the silicon in "
                "steady state. It is the rack's busbar power less the "
                "busbar's loss, times the two converters after it. "
                "Turning the rack down lowers it in proportion, so a "
                "lightly loaded rack cannot pass this line."
            ),
            novice=(
                "This line checks that the chips are really being fed. "
                "It measures the power that arrives at them once "
                "everything has settled. That power is what the rack "
                "takes in, minus the heat lost in the copper bars, "
                "after the two converters have each taken their share. "
                "If you turn the rack down to make the other targets "
                "easy, less arrives at the chips and this line fails."
            ),
            expert="Steady delivered kW ≥ floor. Shedding load fails here.",
        ),
    )


def _points(budget: int) -> Criterion:
    return Criterion(
        id="points-budget", label="Efficiency points spent",
        metric="pointsSpent", op="<=", threshold=budget, unit="points",
        explain_id="stage-loss", equation=_EQ["stage-loss"],
        why=L(
            standard=(
                "A point is one part per thousand added to a stage's "
                "efficiency above the default path's. The lab limits how "
                "many you may add in total, so where you add them is the "
                "decision. The limit is a rule of the exercise; this "
                "twin has no cost model for a better converter."
            ),
            novice=(
                "Each stage has an efficiency, written as parts per "
                "thousand. Raising a stage by one part is one point. "
                "The exercise gives you only so many points to hand "
                "out, which is what makes you choose where they do the "
                "most good. The limit is just a rule of this exercise. "
                "The model does not know what a better converter would "
                "really cost."
            ),
            expert="Σ max(0, η − η_default) over the four stages ≤ budget. An exercise rule, not a cost.",
        ),
    )


def _megawatt() -> Criterion:
    return Criterion(
        id="rack-at-rating", label="The rack draws its rated megawatt",
        metric="busbarKw", op=">=", threshold=1000, unit="kW",
        explain_id="busbar-current", equation=_EQ["busbar-current"],
        why=L(
            standard=(
                "The lab is about a rack at its rating. Less power on "
                "the busbar means less current at any voltage, which "
                "would meet the current limit without solving anything, "
                "so the busbar power is measured."
            ),
            novice=(
                "The exercise is about a rack working at full power. If "
                "you turn the rack down, the current falls whatever the "
                "voltage, and the target would be met without anything "
                "having been fixed. So the grader reads the power the "
                "rack drew in your run."
            ),
            expert="Busbar power measured at the rating; part load lowers I at any V.",
        ),
    )


# --- lab 1: fewer amps, less copper ---------------------------------------------

_AMPS_START = Scenario(bus_volts=54)

FEWER_AMPS = Lab(
    id="fewer-amps-less-copper",
    title="Fewer amps, less copper",
    difficulty=1,
    goal=LabGoal(
        statement=L(
            standard=(
                "The lab starts with the megawatt on a 54 V busbar, "
                "which needs a very large current and a great deal of "
                "copper. Change the distribution voltage so the busbar "
                "carries the same megawatt within a current limit, then "
                "use as little copper as you can."
            ),
            novice=(
                "To begin with, the rack's power travels at 54 volts. "
                "At that voltage the copper bars have to carry an "
                "enormous current and must be very thick. Change the "
                "voltage so the same power can be carried by a much "
                "smaller current. Once that works, see how little "
                "copper the bars can get away with."
            ),
            expert="54 V start. Carry the megawatt under the current limit, then minimise busbar copper.",
        ),
        constraints=[
            L(
                standard="The rack still draws its rated megawatt at the busbar.",
                novice=(
                    "Keep the rack at full power: a million watts "
                    "entering the copper bars. Turning it down does not "
                    "count."
                ),
                expert="Busbar power ≥ 1,000 kW.",
            ),
            L(
                standard="The busbar carries 2,000 A or less, and holds 25 kg of copper or less.",
                novice=(
                    "The current in the bars must be no more than 2,000 "
                    "amps, and the bars must contain no more than 25 "
                    "kilograms of copper."
                ),
                expert="I ≤ 2,000 A; copper ≤ 25 kg.",
            ),
            L(
                standard="No stage efficiency is raised: this lab is about the voltage alone.",
                novice=(
                    "Leave the efficiency settings where they are. This "
                    "exercise is only about the voltage."
                ),
                expert="0 efficiency points spent.",
            ),
        ],
        delivered_work=L(
            standard=(
                "Delivered work is the power reaching the GPUs in steady "
                "state, and it must be at least 896.5 kW."
            ),
            novice=(
                "The chips must still receive at least 896.5 kilowatts "
                "once everything has settled. That is the work the rack "
                "is there to do."
            ),
            expert="Delivered ≥ 896.5 kW in steady state.",
        ),
    ),
    criteria=[
        _work(896.5),
        _megawatt(),
        Criterion(
            id="current-limit", label="Current on the busbar",
            metric="busbarAmps", op="<=", threshold=2000, unit="A", weight=2.0,
            explain_id="busbar-current", equation=_EQ["busbar-current"],
            why=L(
                standard=(
                    "Current is power divided by voltage. At a fixed "
                    "megawatt the only way to bring the current down is "
                    "to raise the voltage."
                ),
                novice=(
                    "The current in the bars is the rack's power "
                    "divided by the voltage. The power is fixed in this "
                    "exercise, so the only way to get a smaller current "
                    "is a higher voltage."
                ),
                expert="I = P/V at fixed P: only V moves it.",
            ),
        ),
        Criterion(
            id="copper-limit", label="Copper in the busbar",
            metric="copperKg", op="<=", threshold=25, unit="kg",
            explain_id="busbar-copper", equation=_EQ["busbar-copper"],
            why=L(
                standard=(
                    "The busbar is sized for the rated current at one "
                    "current density, so its copper scales with that "
                    "current and falls as the voltage rises."
                ),
                novice=(
                    "The bars are made thick enough for the largest "
                    "current the rack could draw. A smaller current "
                    "needs thinner bars, and thinner bars hold less "
                    "copper. So raising the voltage is also what saves "
                    "the copper."
                ),
                expert="Mass ∝ rated I ∝ 1/V at fixed J.",
            ),
        ),
        _points(0),
    ],
    objective=Objective(
        label="Copper in the busbar", metric="copperKg", direction="minimize",
        par=14.9, worst=25, unit="kg",
        explain_id="busbar-copper", equation=_EQ["busbar-copper"],
    ),
    hints=[
        L(
            standard=(
                "Step to the load phase and read the busbar current "
                "beside the bus voltage. Their product is the busbar "
                "power."
            ),
            novice=(
                "Play the run to the step where the rack is at full "
                "load. Look at the current in the bars and at the "
                "voltage. Multiply them and you get the rack's power."
            ),
            expert="At the load phase, V × I is the busbar power.",
        ),
        L(
            standard=(
                "The megawatt is fixed, so current and voltage trade "
                "one for one. Work out the voltage at which the current "
                "meets the limit."
            ),
            novice=(
                "The power is not allowed to change. So if the voltage "
                "goes up ten times, the current comes down ten times. "
                "Divide the power by the largest current allowed to "
                "find the lowest voltage that works."
            ),
            expert="V ≥ P ÷ I_limit.",
        ),
        L(
            standard=(
                "Copper keeps falling as the voltage rises past the "
                "current limit. The voltage input stops at the "
                "announced architecture's own figure, and that is where "
                "the copper is least."
            ),
            novice=(
                "You do not have to stop at the first voltage that "
                "passes. The higher you go, the thinner the bars. The "
                "voltage box will not go above the figure NVIDIA "
                "announced for this design, and that top value needs "
                "the least copper."
            ),
            expert="Copper falls as 1/V to the input's ceiling.",
        ),
    ],
    start=_AMPS_START.model_dump(by_alias=True),
)


# --- lab 2: spend the points where they count -----------------------------------

_POINTS_START = Scenario()

SPEND_POINTS = Lab(
    id="spend-the-points",
    title="Spend the points where they count",
    difficulty=2,
    goal=LabGoal(
        statement=L(
            standard=(
                "The lab starts on the trace's own path. You may add 15 "
                "points of efficiency across the four stages. Get more "
                "power to the GPUs from the same megawatt on the "
                "busbar, then cut what the grid supplies."
            ),
            novice=(
                "The starting settings are the ones the main page "
                "plays. You are allowed to improve the four stages by "
                "15 points in total, shared out however you like. First "
                "get more power to the chips without the rack taking in "
                "any more. Then, with whatever points are left, reduce "
                "the power that has to come from the grid."
            ),
            expert="15 points over four stages. Raise delivered at a pinned megawatt, then minimise grid draw.",
        ),
        constraints=[
            L(
                standard="The busbar power stays at the rack's rated megawatt.",
                novice=(
                    "Keep the rack at full power: a million watts "
                    "entering the copper bars."
                ),
                expert="Busbar input held at 1,000 kW.",
            ),
            L(
                standard="At most 15 efficiency points are spent across the four stages.",
                novice=(
                    "Add no more than 15 points in total to the four "
                    "efficiency settings."
                ),
                expert="Points spent ≤ 15.",
            ),
        ],
        delivered_work=L(
            standard=(
                "Delivered work is the power reaching the GPUs in steady "
                "state, and it must be at least 906.5 kW."
            ),
            novice=(
                "The chips must receive at least 906.5 kilowatts once "
                "everything has settled, which is more than the "
                "starting settings give them."
            ),
            expert="Delivered ≥ 906.5 kW in steady state.",
        ),
    ),
    criteria=[
        _work(906.5),
        _megawatt(),
        _points(15),
    ],
    objective=Objective(
        label="Power drawn from the grid", metric="gridKw",
        direction="minimize", par=1015.178, worst=1020.331, unit="kW",
        explain_id="grid-draw", equation=_EQ["grid-draw"],
    ),
    hints=[
        L(
            standard=(
                "Raise one stage at a time and watch which total moves: "
                "delivered power or grid power. The megawatt is pinned "
                "at the rack busbar, between them."
            ),
            novice=(
                "Improve one stage and see which number changes: the "
                "power the chips get, or the power taken from the grid. "
                "It is never both. The rack's own intake sits between "
                "the two and does not move."
            ),
            expert="The pin is at the busbar: each stage moves exactly one of the two totals.",
        ),
        L(
            standard=(
                "Only the two stages after the busbar raise delivered "
                "power. Between them, a point is worth more on the "
                "stage with the lower efficiency."
            ),
            novice=(
                "Only the two converters after the copper bars can get "
                "more power to the chips. Of those two, a point does "
                "more good on the one that wastes more to begin with."
            ),
            expert="Downstream points raise delivered; worth 1/η each, so the regulator first.",
        ),
        L(
            standard=(
                "Spend just enough on the regulator to reach the "
                "delivered floor. What is left goes before the busbar, "
                "where it lowers the grid draw."
            ),
            novice=(
                "Put only as many points on the regulator at the chip "
                "as it takes to reach the target. Then spend the rest "
                "on a stage before the copper bars, which reduces what "
                "the grid has to send."
            ),
            expert="Minimum on the VRM for the floor, remainder upstream.",
        ),
    ],
    start=_POINTS_START.model_dump(by_alias=True),
)


# --- lab 3: a capped grid feed -----------------------------------------------

_FEED_START = Scenario(bus_volts=54)

CAPPED_FEED = Lab(
    id="a-capped-grid-feed",
    title="A capped grid feed",
    difficulty=3,
    goal=LabGoal(
        statement=L(
            standard=(
                "The site's grid feed is capped, the rack starts on a "
                "54 V busbar, and the megawatt it asks for needs more "
                "from the grid than the cap allows. Choose the voltage, "
                "spend 20 efficiency points and size the rack's draw so "
                "the feed is respected and the GPUs get as much as "
                "possible."
            ),
            novice=(
                "This site can take only so much power from the grid, "
                "and the rack, starting at 54 volts, asks for more than "
                "that. You can change the voltage, hand out 20 points "
                "of efficiency, and turn the rack's power up or down. "
                "Stay inside the grid limit and get as much power to "
                "the chips as you can."
            ),
            expert="Grid-capped, 54 V start. Pick V, place 20 points, size the load; maximise delivered.",
        ),
        constraints=[
            L(
                standard="The grid supplies 1,000 kW or less.",
                novice="No more than 1,000 kilowatts may be taken from the grid.",
                expert="Grid ≤ 1,000 kW.",
            ),
            L(
                standard="At most 20 efficiency points are spent across the four stages.",
                novice=(
                    "Add no more than 20 points in total to the four "
                    "efficiency settings."
                ),
                expert="Points spent ≤ 20.",
            ),
            L(
                standard="The busbar holds 15 kg of copper or less.",
                novice=(
                    "The copper bars in the rack must contain no more "
                    "than 15 kilograms of copper."
                ),
                expert="Copper ≤ 15 kg.",
            ),
        ],
        delivered_work=L(
            standard=(
                "Delivered work is the power reaching the GPUs in steady "
                "state, and it must be at least 895 kW."
            ),
            novice=(
                "The chips must receive at least 895 kilowatts once "
                "everything has settled."
            ),
            expert="Delivered ≥ 895 kW in steady state.",
        ),
    ),
    criteria=[
        _work(895),
        Criterion(
            id="grid-cap", label="Power drawn from the grid",
            metric="gridKw", op="<=", threshold=1000, unit="kW", weight=2.0,
            explain_id="grid-draw", equation=_EQ["grid-draw"],
            why=L(
                standard=(
                    "The grid supplies the busbar's power divided by "
                    "the efficiencies of the two stages before it. To "
                    "fit under a cap, either the rack draws less or "
                    "those stages lose less."
                ),
                novice=(
                    "The grid has to send what the rack takes in plus "
                    "what the rectifier and the row line waste. To stay "
                    "under the limit you can turn the rack down, or "
                    "make those two stages waste less, or both."
                ),
                expert="Grid = busbar ÷ (η_busway × η_rect). Fit by load or by upstream η.",
            ),
        ),
        _points(20),
        Criterion(
            id="copper-limit", label="Copper in the busbar",
            metric="copperKg", op="<=", threshold=15, unit="kg",
            explain_id="busbar-copper", equation=_EQ["busbar-copper"],
            why=L(
                standard=(
                    "The busbar is sized for the rack's rated megawatt "
                    "at the chosen voltage, not for today's load, so "
                    "turning the rack down saves no copper. Only the "
                    "voltage does."
                ),
                novice=(
                    "The bars are built for the most power the rack "
                    "could ever draw. Running the rack below that does "
                    "not make them any thinner. The only setting that "
                    "changes how much copper is needed is the voltage."
                ),
                expert="Sized at the rating: mass depends on V only, not on the load.",
            ),
        ),
        Criterion(
            id="ledger-closes", label="Watts the ledger cannot account for",
            metric="ledgerGapWatts", op="==", threshold=0, unit="W",
            explain_id="ledger", equation=_EQ["ledger"],
            why=L(
                standard=(
                    "Grid power must equal delivered power plus every "
                    "stage's loss, exactly. With a cap at one end and a "
                    "floor at the other, the losses are the whole gap "
                    "between them."
                ),
                novice=(
                    "Everything taken from the grid must show up either "
                    "at the chips or as heat lost in a stage. Here the "
                    "grid is limited and the chips need a minimum, so "
                    "the heat lost along the way is exactly the "
                    "difference you have to shrink."
                ),
                expert="grid − delivered − Σ loss = 0. The losses are the margin between cap and floor.",
            ),
        ),
    ],
    objective=Objective(
        label="Power reaching the GPUs", metric="deliveredKw",
        direction="maximize", par=897.9, worst=895, unit="kW",
        explain_id="stage-loss", equation=_EQ["stage-loss"],
    ),
    hints=[
        L(
            standard=(
                "Deal with the copper first. It depends on the voltage "
                "alone, and the voltage also sets the busbar's own "
                "loss."
            ),
            novice=(
                "Start with the copper limit. Only the voltage changes "
                "it. The voltage also decides how much power the bars "
                "waste as heat."
            ),
            expert="Voltage first: it alone sets copper, and the busbar I²R.",
        ),
        L(
            standard=(
                "With the grid capped, the megawatt is no longer the "
                "fixed point. Delivered power is the grid's power times "
                "every stage's efficiency, so the rack's draw has to "
                "come down until the grid figure fits."
            ),
            novice=(
                "In this exercise the limit is at the grid end, not at "
                "the rack. What the chips get is the grid's power after "
                "every stage has taken its share. So lower the rack's "
                "power until the grid figure is just inside the limit."
            ),
            expert="The pin moves to the grid: delivered = grid × Π η. Size the load to the cap.",
        ),
        L(
            standard=(
                "Every stage now multiplies the same capped supply, so "
                "a point is worth most where the efficiency is lowest. "
                "Spend the points there, then raise the rack's draw one "
                "step at a time until the grid cap stops you."
            ),
            novice=(
                "Because the grid's power is the fixed amount now, "
                "every stage takes its share of the same supply. A "
                "point helps most on the stage that wastes the most. "
                "Put the points there, then turn the rack's power up a "
                "little at a time and stop just before the grid limit."
            ),
            expert="Points on the weakest stage (1/η), then load up to the cap.",
        ),
    ],
    start=_FEED_START.model_dump(by_alias=True),
)


LABS: list[Lab] = [FEWER_AMPS, SPEND_POINTS, CAPPED_FEED]
LABS_BY_ID: dict[str, Lab] = {lab.id: lab for lab in LABS}


# --- answers and cheap tricks (never served) ---------------------------------

REFERENCE_SOLUTIONS: dict[str, Scenario] = {
    FEWER_AMPS.id: Scenario(bus_volts=800),
    SPEND_POINTS.id: Scenario(vrm_permille=930, rectifier_permille=990),
    CAPPED_FEED.id: Scenario(bus_volts=800, busbar_watts=980_000, vrm_permille=940),
}

_DARK = {"busbar_watts": 0}

GAMING_ATTEMPTS: dict[str, dict[str, Scenario]] = {
    FEWER_AMPS.id: {
        "zero load": Scenario(bus_volts=54, **_DARK),
        "turn the rack down at 54 V": Scenario(bus_volts=54, busbar_watts=100_000),
        "just enough voltage for the amps": Scenario(bus_volts=400),
        "buy efficiency instead of voltage": Scenario(
            bus_volts=54, dcdc_permille=990, vrm_permille=950,
        ),
        "raise voltage and efficiency": Scenario(bus_volts=800, vrm_permille=930),
    },
    SPEND_POINTS.id: {
        "zero load": Scenario(**_DARK),
        "every stage at its best": Scenario(
            rectifier_permille=995, busway_permille=999,
            dcdc_permille=990, vrm_permille=950,
        ),
        "all fifteen points upstream": Scenario(
            rectifier_permille=995, busway_permille=999,
        ),
        "spread the points evenly": Scenario(
            rectifier_permille=989, busway_permille=999,
            dcdc_permille=979, vrm_permille=923,
        ),
        "ten points on the stronger converter": Scenario(dcdc_permille=985),
        "a lighter rack": Scenario(busbar_watts=900_000, vrm_permille=935),
    },
    CAPPED_FEED.id: {
        "zero load": Scenario(bus_volts=800, **_DARK),
        "ignore the cap": Scenario(bus_volts=800, vrm_permille=940),
        "turn the rack down and spend nothing": Scenario(
            bus_volts=800, busbar_watts=980_000,
        ),
        "every stage at its best": Scenario(
            bus_volts=800, busbar_watts=990_000, rectifier_permille=995,
            busway_permille=999, dcdc_permille=990, vrm_permille=950,
        ),
        "stay at 54 V": Scenario(
            bus_volts=54, busbar_watts=980_000, vrm_permille=940,
        ),
    },
}


def grade_scenario(lab_id: str, scenario: Scenario) -> LabResult:
    """Run the ledger on the reader's scenario and grade the result.

    Pure and deterministic. Raises ``KeyError`` for an unknown lab id
    (``main.py`` turns that into a 404).
    """
    lab = LABS_BY_ID[lab_id]
    trace = simulate_scenario(scenario)
    metrics = measure(scenario, trace, scenario_summary(scenario))
    return grade(lab, metrics)
