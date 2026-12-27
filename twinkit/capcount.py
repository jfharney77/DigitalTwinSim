"""Cap or count: more nodes at a lower clock, under a fixed power budget (DCI-198).

A node's watts at core clock ``f`` are a static part, a dynamic part that goes
as frequency times voltage squared (voltage falling with frequency), the memory
in proportion to the bandwidth actually used, and everything else held fixed:

    P(f) = P_static + D (f / f_max) (V(f) / V_max)^2 + M u(f) + rest

Throughput is normalised so that a node limited only by its cores does 1 at
``f_max``. ``m`` is what the memory system alone would allow. Two ways compute
and memory time can combine bracket real codes:

* ``roofline`` (full overlap): ``X = min(f / f_max, m)``
* ``additive`` (no overlap):   ``X = 1 / (f_max / f + 1 / m)``

Bandwidth used is ``u = X / m``. A rack holds ``N <= slots`` nodes with
``N P(f) <= budget`` and does ``T = N X(f)``. ``P`` rises strictly with ``f``
and ``X`` never falls, so for a given ``N`` the largest feasible clock is a
best one, and the search is over ``N``. With the budget binding,
``T = budget X / P``: throughput stops rising with ``N`` once ``f_N`` falls
below the clock that minimises energy per unit of work.

Every default here is an estimate or a twin's illustrative figure. Pure: no IO,
no clock, no randomness.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = [
    "OVERLAPS", "VfCurve", "NodeModel", "Row", "node_throughput",
    "memory_use", "node_power", "f_for_count", "plan", "uncapped_count",
    "best_row", "cheapest_row", "energy_optimal_f", "break_even_node_cost",
]

OVERLAPS = ("roofline", "additive")

#: Halvings of the clock interval: far below a hertz.
_BISECTIONS = 60


@dataclass(frozen=True)
class VfCurve:
    """Voltage linear in frequency between two points. Estimates."""

    f_min: float = 1.5
    f_max: float = 3.0
    v_min: float = 0.65
    v_max: float = 0.90

    def volts(self, f: float) -> float:
        span = (f - self.f_min) / (self.f_max - self.f_min)
        return self.v_min + (self.v_max - self.v_min) * span


@dataclass(frozen=True)
class NodeModel:
    static_w: float = 90.0
    #: Core dynamic watts at f_max and V_max.
    dynamic_w: float = 378.0
    #: Memory watts at the full bandwidth.
    memory_w: float = 32.0
    rest_w: float = 100.0
    vf: VfCurve = VfCurve()

    def cores_watts(self, f: float) -> float:
        v = self.vf.volts(f) / self.vf.v_max
        return self.static_w + self.dynamic_w * (f / self.vf.f_max) * v * v


@dataclass(frozen=True)
class Row:
    """A rack of ``nodes`` at the largest clock the budget allows."""

    nodes: int
    f_ghz: float
    node_watts: float
    cores_watts: float
    memory_watts: float
    rest_watts: float
    rack_watts: float
    throughput: float
    #: Dollars per year per unit of throughput.
    cost_per_unit: float


def _check(overlap: str) -> None:
    if overlap not in OVERLAPS:
        raise ValueError(f"overlap must be one of {OVERLAPS}, not {overlap!r}")


def node_throughput(f: float, m: float, overlap: str,
                    node: NodeModel = NodeModel()) -> float:
    _check(overlap)
    x = f / node.vf.f_max
    if overlap == "roofline":
        return min(x, m)
    return 1.0 / (1.0 / x + 1.0 / m)


def memory_use(f: float, m: float, overlap: str,
               node: NodeModel = NodeModel()) -> float:
    """Share of the full memory bandwidth in use."""
    return node_throughput(f, m, overlap, node) / m


def node_power(f: float, m: float, overlap: str,
               node: NodeModel = NodeModel()) -> float:
    return (node.cores_watts(f)
            + node.memory_w * memory_use(f, m, overlap, node)
            + node.rest_w)


def f_for_count(n: int, budget: float, m: float, overlap: str,
                node: NodeModel = NodeModel()) -> float | None:
    """``min(f_max, P^-1(budget / n))``, or None if ``n`` nodes do not fit
    even at ``f_min``. The answer is on the feasible side."""
    share = budget / n
    lo, hi = node.vf.f_min, node.vf.f_max
    if node_power(hi, m, overlap, node) <= share:
        return hi
    if node_power(lo, m, overlap, node) > share:
        return None
    for _ in range(_BISECTIONS):
        mid = (lo + hi) / 2
        if node_power(mid, m, overlap, node) <= share:
            lo = mid
        else:
            hi = mid
    return lo


def _row(n: int, f: float, m: float, overlap: str, node_cost: float,
         energy_price: float, node: NodeModel) -> Row:
    cores = node.cores_watts(f)
    memory = node.memory_w * memory_use(f, m, overlap, node)
    watts = cores + memory + node.rest_w
    throughput = n * node_throughput(f, m, overlap, node)
    return Row(
        nodes=n, f_ghz=f, node_watts=watts, cores_watts=cores,
        memory_watts=memory, rest_watts=node.rest_w, rack_watts=n * watts,
        throughput=throughput,
        cost_per_unit=(n * node_cost + energy_price * n * watts) / throughput,
    )


def plan(budget: float, slots: int, m: float, overlap: str, node_cost: float,
         energy_price: float, node: NodeModel = NodeModel()) -> list[Row]:
    """One row per node count that fits, 1 to ``slots``. ``node_cost`` is
    dollars per node-year, ``energy_price`` dollars per watt-year."""
    rows = []
    for n in range(1, slots + 1):
        f = f_for_count(n, budget, m, overlap, node)
        if f is None:
            break
        rows.append(_row(n, f, m, overlap, node_cost, energy_price, node))
    return rows


def uncapped_count(rows: list[Row], node: NodeModel = NodeModel()) -> int:
    """The most nodes that run at ``f_max`` (0 if even one is capped)."""
    return max((r.nodes for r in rows if r.f_ghz >= node.vf.f_max), default=0)


def best_row(rows: list[Row]) -> Row:
    """Most throughput; the fewest nodes among equals."""
    top = max(r.throughput for r in rows)
    return next(r for r in rows if r.throughput >= top - 1e-9)


def cheapest_row(rows: list[Row]) -> Row:
    """Least cost per unit; the most nodes among equals, so that a rack with
    room to spare is not reported as one node."""
    low = min(r.cost_per_unit for r in rows)
    return [r for r in rows if r.cost_per_unit <= low + 1e-6][-1]


def energy_optimal_f(m: float, overlap: str,
                     node: NodeModel = NodeModel()) -> float:
    """The clock with the least watts per unit of work (ternary search; the
    ratio has one minimum in the range)."""
    lo, hi = node.vf.f_min, node.vf.f_max

    def per_unit(f: float) -> float:
        return node_power(f, m, overlap, node) / node_throughput(f, m, overlap, node)

    for _ in range(200):
        a, b = lo + (hi - lo) / 3, hi - (hi - lo) / 3
        if per_unit(a) <= per_unit(b):
            hi = b
        else:
            lo = a
    return (lo + hi) / 2


def break_even_node_cost(base: Row, capped: Row,
                         energy_price: float) -> tuple[str, float | None]:
    """When is ``capped`` cheaper per unit of work than ``base``?

    Setting ``(N c + e W) / T`` equal for the two gives
    ``c* = e (W_a / T_a - W_b / T_b) / (N_b / T_b - N_a / T_a)``.

    Returns ``("below", c*)`` (cheaper only while a node-year costs less),
    ``("always", None)``, ``("never", None)`` or ``("above", c*)``.
    """
    nodes = capped.nodes / capped.throughput - base.nodes / base.throughput
    energy = energy_price * (base.rack_watts / base.throughput
                             - capped.rack_watts / capped.throughput)
    if abs(nodes) < 1e-9:
        return ("always", None) if energy > 1e-9 else ("never", None)
    if nodes > 0:
        return ("below", energy / nodes) if energy > 0 else ("never", None)
    return ("always", None) if energy >= 0 else ("above", energy / nodes)
