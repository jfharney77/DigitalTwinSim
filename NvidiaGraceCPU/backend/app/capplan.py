"""Cap or count: should the fixed-budget rack run fewer nodes flat out, or
more nodes at a lower clock? (DCI-198, ``GET /api/capplan``.)

Pure: the arithmetic is ``twinkit.capcount``; the node's watts and the budget
are the engine's own figures. Nothing here touches the trace. Everything the
model adds (the voltage curve, the slot count, the prices) is an estimate.
The proofs and the break-even are written out in ``../../spec_cap_or_count.md``.
"""

from __future__ import annotations

from typing import Literal

from twinkit.capcount import (
    NodeModel,
    Row,
    VfCurve,
    best_row,
    break_even_node_cost,
    cheapest_row,
    energy_optimal_f,
    node_power,
    node_throughput,
    plan,
    uncapped_count,
)
from twinkit.models import CamelModel

from .engine import (
    BANDWIDTH_GBPS,
    BUDGET_WATTS,
    IDLE_CORES_WATTS,
    LPDDR_MW_PER_GBPS,
    MODULE_WATTS,
    REST_WATTS,
    memory_watts,
)
from .leveling import L

Overlap = Literal["roofline", "additive"]

VF = VfCurve(f_min=1.5, f_max=3.0, v_min=0.65, v_max=0.90)
_MEMORY_W = memory_watts(BANDWIDTH_GBPS, LPDDR_MW_PER_GBPS)
NODE = NodeModel(
    static_w=IDLE_CORES_WATTS,
    dynamic_w=MODULE_WATTS - _MEMORY_W - IDLE_CORES_WATTS,
    memory_w=_MEMORY_W,
    rest_w=REST_WATTS["load"],
    vf=VF,
)

SLOTS = 48
NODE_COST = 8_000.0  # dollars per node-year, capital spread over five years
ENERGY_PRICE = 0.15  # dollars per kWh
PUE = 1.3
#: The two workloads the panel offers: what the memory system alone allows.
MEMORY_BOUND_M = 0.4
COMPUTE_BOUND_M = 2.0


class CapRow(CamelModel):
    nodes: int
    f_ghz: float
    cores_watts: float
    memory_watts: float
    rest_watts: float
    node_watts: float
    rack_watts: float
    throughput: float
    cost_per_unit: float


class LowClock(CamelModel):
    """The full-speed fleet, unchanged in number, run at the lowest clock."""

    nodes: int
    f_ghz: float
    rack_watts: float
    throughput_loss_pct: float
    saving_per_year: float


class CapPlanResponse(CamelModel):
    overlap: Overlap
    overlap_name: str
    m: float
    budget_watts: int
    slots: int
    node_cost: float
    energy_price: float
    pue: float
    intro: str
    overlap_note: str
    verdict: str
    other_model: str
    same_reading: str
    how_to_cap: str
    uncapped: CapRow
    filled: CapRow
    rows: list[CapRow]
    throughput_gain_pct: float
    cost_change_pct: float
    # "always", "never", "below" or "above" the break-even node cost.
    break_even_kind: str
    break_even_node_cost: float | None
    cheapest_nodes: int
    energy_optimal_ghz: float
    low_clock: LowClock
    estimates: list[str]


OVERLAP_NAMES = {
    "roofline": "roofline model (compute and memory overlap fully)",
    "additive": "additive model (compute and memory take turns)",
}


def _wire(r: Row) -> CapRow:
    """Rounded for the wire, with the node ledger still closing exactly: the
    cores are the node less the other two, all at one decimal."""
    node = round(r.node_watts, 1)
    mem = round(r.memory_watts, 1)
    return CapRow(
        nodes=r.nodes,
        f_ghz=round(r.f_ghz, 3),
        cores_watts=round(node - mem - r.rest_watts, 1),
        memory_watts=mem,
        rest_watts=r.rest_watts,
        node_watts=node,
        rack_watts=round(r.rack_watts, 1),
        throughput=round(r.throughput, 2),
        cost_per_unit=round(r.cost_per_unit),
    )


def _solve(overlap: str, m: float, node_cost: float, energy_price: float,
           slots: int):
    watt_year = energy_price * 8760 / 1000 * PUE
    rows = plan(BUDGET_WATTS, slots, m, overlap, node_cost, watt_year, NODE)
    full = uncapped_count(rows, NODE)
    base = rows[full - 1]
    top = best_row(rows[full - 1:])
    if top.nodes == base.nodes:
        kind, limit = "never", None
    else:
        kind, limit = break_even_node_cost(base, top, watt_year)
    gain = 100 * (top.throughput / base.throughput - 1)
    # With both prices at zero there is no cost to compare.
    change = (100 * (top.cost_per_unit / base.cost_per_unit - 1)
              if base.cost_per_unit else 0.0)
    return rows, base, top, kind, limit, gain, change, watt_year


def _money(v: float) -> str:
    return f"${v:,.0f}"


def _cost_words(change: float) -> str:
    if change < -0.05:
        return f"{-change:.1f}% less"
    if change > 0.05:
        return f"{change:.1f}% more"
    return "the same"


def _verdict(overlap: str, base: Row, top: Row, kind: str, limit: float | None,
             gain: float, change: float, node_cost: float) -> str:
    name = OVERLAP_NAMES[overlap]
    a, b = base.nodes, top.nodes
    if a == b:
        return L(
            standard=f"Under the {name}: run {a} nodes at full speed. No count of "
            "capped nodes that fits does more work.",
            novice=(
                f"Using the {name}: keep {a} computers running as fast as "
                "they go. Slowing them down to fit in more does not get any "
                "extra work done here, so there is nothing to buy."
            ),
            expert=f"{name}: {a} at f_max; no capped count beats it.",
        )
    ghz = f"{top.f_ghz:.2f} GHz"
    more = f"{b} nodes capped at {ghz} do {gain:.1f}% more work than {a} at full speed"
    pays = kind == "always" or (
        limit is not None and (node_cost < limit if kind == "below" else node_cost > limit)
    )
    if kind == "always":
        price = (
            f"Each unit of work also costs {_cost_words(change)} at "
            f"{_money(node_cost)} a node-year, and less at any node price."
        )
    elif kind == "never":
        price = (
            f"Each unit of work costs {_cost_words(change)} at "
            f"{_money(node_cost)} a node-year, and capping pays at no node price."
        )
    else:
        price = (
            f"At {_money(node_cost)} a node-year each unit of work costs "
            f"{_cost_words(change)}; capping is the cheaper choice only "
            f"{kind} {_money(limit or 0)} a node-year."
        )
    head = "Cap and add nodes" if pays else "Run fewer nodes at full speed"
    return L(
        standard=f"Under the {name}: {head.lower()}. {more}. {price}",
        novice=(
            f"Using the {name}. The building lets the rack draw a fixed "
            "amount of power, so you can run a few computers fast or more "
            f"computers slowly. {more}. {price} A unit of work here means "
            "one computer's worth of work when nothing but its processor "
            f"holds it back. The answer: {head.lower()}."
        ),
        expert=(
            f"{name}: {head.lower()}. {b}x{ghz} vs {a}x f_max: +{gain:.1f}% "
            f"work. {price}"
        ),
    )


def _other(overlap: str, m: float, node_cost: float, energy_price: float,
           slots: int) -> str:
    other = "additive" if overlap == "roofline" else "roofline"
    _, base, top, _, _, gain, change, _ = _solve(other, m, node_cost, energy_price, slots)
    if top.nodes == base.nodes:
        return L(
            standard=f"The same code under the {OVERLAP_NAMES[other]}: no capped "
            f"count does more work than {base.nodes} nodes at full speed.",
            novice=(
                "The other way of adding up the time, the "
                f"{OVERLAP_NAMES[other]}, also finds nothing to gain: keep "
                f"{base.nodes} computers running as fast as they go."
            ),
            expert=f"{other}: {base.nodes} at f_max.",
        )
    cost = _cost_words(change)
    return L(
        standard=f"The same code under the {OVERLAP_NAMES[other]}: {top.nodes} nodes "
        f"do {gain:.1f}% more work and each unit costs {cost}. Sweep the real "
        "code across clock speeds to learn which model it follows.",
        novice=(
            "The other way of adding up the time gives a different answer "
            f"for the same program. Under the {OVERLAP_NAMES[other]}, "
            f"{top.nodes} computers do {gain:.1f}% more work and each unit "
            f"costs {cost}. Nobody can tell which applies by guessing: run "
            "the real program at several clock speeds and see."
        ),
        expert=(
            f"{other}: {top.nodes} nodes, +{gain:.1f}% work, cost/unit "
            f"{cost}. Measure by frequency sweep."
        ),
    )


def _same_reading(m: float, node_cost: float, energy_price: float,
                  slots: int) -> str:
    """The two models are given the same code, not the same meter reading.
    Say what happens when the reading is what is held fixed."""
    if m >= 1:
        return ""
    at_max = node_throughput(VF.f_max, m, "additive", NODE) / m
    matched = 1 / at_max  # the roofline m that shows the same reading at f_max
    add = _solve("additive", m, node_cost, energy_price, slots)
    roof = _solve("roofline", matched, node_cost, energy_price, slots)
    same_code = _solve("roofline", m, node_cost, energy_price, slots)
    # Only say the order reverses when it does.
    if not (same_code[5] > add[5] + 0.05 and add[5] > roof[5] + 0.05):
        return ""
    used, add_gain, roof_gain = f"{100 * at_max:.0f}%", f"{add[5]:.1f}%", f"{roof[5]:.1f}%"
    return L(
        standard="Both models here get the same code, so at full speed they predict "
        f"different memory use: 100% for the roofline, {used} for the additive "
        f"model. Start instead from a measured {used} and the order reverses: "
        f"the roofline calls the code compute-limited and gains {roof_gain}, "
        f"the additive model gains {add_gain}. A bandwidth reading alone does "
        "not settle it.",
        novice=(
            "A warning about reading a meter. Both models on this page are "
            "told the same facts about the program, so at full speed they "
            "disagree about how busy the memory is: all of the time for one, "
            f"{used} of the time for the other. If instead you measured {used} "
            "and fed that to both, they would swap places: the one that "
            f"overlaps would gain only {roof_gain} from more computers, and "
            f"the one that takes turns would gain {add_gain}. One reading of "
            "the memory is not enough to decide."
        ),
        expert=(
            f"Same code: u(f_max) 100% vs {used}. Same reading {used}: roofline "
            f"{roof_gain}, additive {add_gain}. Ranking reverses."
        ),
    )


def cap_plan(overlap: str = "roofline", m: float = MEMORY_BOUND_M,
             node_cost: float = NODE_COST, energy_price: float = ENERGY_PRICE,
             slots: int = SLOTS) -> CapPlanResponse:
    rows, base, top, kind, limit, gain, change, watt_year = _solve(
        overlap, m, node_cost, energy_price, slots)
    f_min = VF.f_min
    slow_watts = base.nodes * node_power(f_min, m, overlap, NODE)
    slow_work = base.nodes * node_throughput(f_min, m, overlap, NODE)
    cheapest = cheapest_row(rows[base.nodes - 1:])
    return CapPlanResponse(
        overlap=overlap,
        overlap_name=OVERLAP_NAMES[overlap],
        m=m,
        budget_watts=BUDGET_WATTS,
        slots=slots,
        node_cost=node_cost,
        energy_price=energy_price,
        pue=PUE,
        intro=L(
            standard="The rack's power is fixed. Lower a node's clock and its core "
            "watts fall faster than its speed, so more nodes fit. Whether "
            "that pays depends on how much of the work waits for memory, and "
            "on whether computing and waiting overlap. Every figure here is "
            "a what-if built on estimates.",
            novice=(
                "A rack is a cabinet of servers, and the building lets it "
                "draw only so much electricity. A processor run a little "
                "slower uses much less power, so you can switch on more "
                "servers. Is that worth it? It depends on whether your "
                "program spends its time calculating or waiting for data "
                "from memory, and on whether it can do both at once. The "
                "numbers on this page are estimates, meant to show the "
                "shape of the answer."
            ),
            expert=(
                "Fixed budget; clock cap vs node count. P(f) superlinear, "
                "X(f) set by memory fraction and overlap. Estimates throughout."
            ),
        ),
        overlap_note=L(
            standard="Roofline: a node's work is the lower of what its cores and its "
            "memory allow. Additive: core time and memory time add up.",
            novice=(
                "Choose how the two kinds of time combine. Overlap means the "
                "processor keeps calculating while data is on its way, so "
                "only the slower of the two counts (the roofline model). "
                "Taking turns means it does one and then the other, so both "
                "times add up (the additive model). Real programs fall "
                "between the two."
            ),
            expert="Roofline: X = min(f/fmax, m). Additive: X = 1/(fmax/f + 1/m).",
        ),
        verdict=_verdict(overlap, base, top, kind, limit, gain, change, node_cost),
        other_model=_other(overlap, m, node_cost, energy_price, slots),
        same_reading=_same_reading(m, node_cost, energy_price, slots),
        how_to_cap=L(
            standard="NVIDIA's Grace tuning guide gives two controls: a maximum clock "
            "(cpufreq scaling_max_freq) and a power limit per socket (hwmon "
            "power1_cap, which counts memory and regulator loss too). It "
            "publishes no voltage curve and no power-against-clock data.",
            novice=(
                "On a real Grace server you can do this two ways, according "
                "to NVIDIA's tuning guide: tell the operating system the "
                "highest speed the processor may use, or give each processor "
                "a power limit in watts. The guide does not say how many "
                "watts a given speed costs, so that part of this page is an "
                "estimate."
            ),
            expert="scaling_max_freq or socket power1_cap (incl. DRAM, VR loss). No V/f published.",
        ),
        uncapped=_wire(base),
        filled=_wire(top),
        rows=[_wire(r) for r in rows[base.nodes - 1:]],
        throughput_gain_pct=round(gain, 1),
        cost_change_pct=round(change, 1),
        break_even_kind=kind,
        break_even_node_cost=None if limit is None else round(limit),
        cheapest_nodes=cheapest.nodes,
        energy_optimal_ghz=round(energy_optimal_f(m, overlap, NODE), 2),
        low_clock=LowClock(
            nodes=base.nodes,
            f_ghz=f_min,
            rack_watts=round(slow_watts),
            throughput_loss_pct=round(100 * (1 - slow_work / base.throughput), 1),
            saving_per_year=round((base.rack_watts - slow_watts) * watt_year),
        ),
        estimates=[
            f"Clock range {VF.f_min} to {VF.f_max} GHz and voltage "
            f"{VF.v_min} to {VF.v_max} V, linear (estimate; no published curve).",
            f"{slots} node slots in the rack (estimate).",
            f"{_money(node_cost)} per node-year, ${energy_price:.2f} per kWh, "
            f"PUE {PUE} (illustrative).",
            "Memory bandwidth is assumed not to fall with the core clock, so "
            "the roofline result is an upper bound.",
            "The rest of the node stays at "
            f"{REST_WATTS['load']} W at every clock, fans included.",
        ],
    )


# Build the panel's four cases at import, so their prose is registered for the
# reading level before the first request and the leveling tests can see it.
for _overlap in ("roofline", "additive"):
    for _m in (MEMORY_BOUND_M, COMPUTE_BOUND_M):
        cap_plan(_overlap, _m)
