"""Which join plan runs, and what it costs (DCI-398).

Pure arithmetic: no IO, no clock, no randomness. ``exchange.py`` prices one join
order under a distribution the reader picks. This module asks the question
before that one: which order and which distribution does the planner choose,
given what it can know about each table?

The model, in exact integers (bytes, 1 GB = 10**9):

* **Orders.** A left-deep plan over three relations that never makes a cross
  join starts from ``orders`` and one of the other two, so there are two orders:
  ``P1 = (orders, customers), returns`` (the order the SQL is written in) and
  ``P2 = (orders, returns), customers``.
* **Distributions.** Each join is partitioned or broadcast: 2 x 4 = 8 plans.
* **Wire.** With ``W`` workers and rows spread evenly, a partitioned join moves
  ``(W-1)/W`` of both sides and a broadcast moves ``(W-1)`` copies of the build
  side. Broadcast sends less exactly when ``build < probe / (W-1)``
  (``spec_join.md``, Lemma 1).
* **Memory.** A build row costs its width plus ``HASH_OVERHEAD_BYTES``. A
  broadcast puts the whole table on every worker; a partitioned join puts the
  hottest worker's share there (``1/W`` with no skew). Both hash tables of a
  plan are held at once, so the peak is their sum.
* **Spill.** ``spill_passes`` is the Grace hash join's count of rounds of
  splitting by ``SPILL_FANOUT`` until a piece fits (Lemma 3). It is a textbook
  figure: Trino documents one level of spilling, off by default.
* **What the planner knows.** With statistics on every table the cheapest plan
  on the wire that the broadcast cap allows and that fits in memory is chosen,
  and the smaller input of each join is the build side. If any table has none,
  the written order is kept with the right-hand table as the build side, and a
  join that touches the table with no statistics is partitioned.

What is Trino's (read 2026-12-17, see ``SOURCE_REFS``): the AUTOMATIC defaults,
the fall back to ELIMINATE_CROSS_JOINS without statistics, hash-distributed
joins when no cost can be computed, the 100MB broadcast cap, the right-hand
table as the build side in syntactic order, and query.max-memory-per-node at
30% of the heap. What is an estimate: the row widths after projection for
``returns`` and for a joined row, the hash overhead per row, the heap, the spill
fan-out, an even spread of rows over workers, and choosing by bytes on the wire
alone (Trino's cost also weighs CPU and memory). Dynamic filtering is not
modelled. Costs are bytes and memory, not time.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

from twinkit.models import CamelModel

from .engine import (
    CUSTOMERS,
    ORDERS,
    RETURNS,
    ROWS_JOINED_M,
    WORKER_COUNT,
    rows_kept_by_engine_m,
    rows_moved_m,
)
from .exchange import (
    HEAP_GB,
    INTERMEDIATE_BYTES_PER_ROW,
    MEMORY_LIMIT_GB,
    NARROW_RETURNS_BYTES_PER_ROW,
)
from .leveling import L

Distribution = Literal["partitioned", "broadcast"]
DISTRIBUTIONS: tuple[Distribution, ...] = ("partitioned", "broadcast")

GB = 10**9
MB = 10**6
M_ROWS = 10**6

#: Estimate: bytes of hash-table bookkeeping per build row, on top of the row.
HASH_OVERHEAD_BYTES = 24
#: Trino's documented default for ``join-max-broadcast-table-size``.
BROADCAST_CAP_MB = 100
#: Estimate: partitions per spill pass. Trino splits a build table into
#: ``task.concurrency`` partitions, which defaults to the node's physical CPU
#: count between 2 and 32; 16 is assumed here.
SPILL_FANOUT = 16
#: 30% of an assumed 64 GB heap (``exchange.py``), in bytes.
MEMORY_PER_NODE_BYTES = round(MEMORY_LIMIT_GB * 1000) * MB

SOURCE_REFS = (
    ("Trino documentation, Cost-based optimizations (join enumeration, the 100MB cap, syntactic order)",
     "https://trino.io/docs/current/optimizer/cost-based-optimizations.html"),
    ("Trino documentation, General properties (join-distribution-type without statistics)",
     "https://trino.io/docs/current/admin/properties-general.html"),
    ("Trino documentation, Table statistics (ANALYZE when another system wrote the data)",
     "https://trino.io/docs/current/optimizer/statistics.html"),
    ("Trino documentation, Hive connector (table statistics)",
     "https://trino.io/docs/current/connector/hive.html"),
    ("Trino documentation, Spill to disk (one level, off by default)",
     "https://trino.io/docs/current/admin/spill.html"),
    ("Trino documentation, Spilling properties (spill-enabled)",
     "https://trino.io/docs/current/admin/properties-spilling.html"),
    ("Trino documentation, Task properties (task.concurrency)",
     "https://trino.io/docs/current/admin/properties-task.html"),
    ("Dell Data Analytics Engine documentation, Cost-based optimizations",
     "https://dell.starburst.io/latest/optimizer/cost-based-optimizations.html"),
    ("Dell Data Analytics Engine documentation, General properties",
     "https://dell.starburst.io/latest/admin/properties-general.html"),
)


# --- the relations ------------------------------------------------------------


@dataclass(frozen=True)
class Relation:
    """What reaches the join from one source."""

    id: str
    label: str
    rows: int               # after source pushdown and the engine's own filter
    wire_bytes: int         # bytes per row after projection
    width_is_estimate: bool
    has_stats: bool         # the connector can give the planner statistics

    @property
    def size(self) -> int:
        return self.rows * self.wire_bytes


#: The CSV table was written by another system, and nobody has run ANALYZE on it.
DEFAULT_STATS = {"orders": True, "customers": True, "returns": False}


def relations(stats: dict[str, bool] | None = None) -> dict[str, Relation]:
    known = {**DEFAULT_STATS, **(stats or {})}
    return {
        "orders": Relation(
            "orders", "filtered orders", rows_moved_m(ORDERS) * M_ROWS,
            ORDERS.moved_bytes_per_row, False, known["orders"]),
        "customers": Relation(
            "customers", "EMEA customers", rows_moved_m(CUSTOMERS) * M_ROWS,
            CUSTOMERS.moved_bytes_per_row, False, known["customers"]),
        "returns": Relation(
            "returns", "damaged returns", rows_kept_by_engine_m(RETURNS) * M_ROWS,
            NARROW_RETURNS_BYTES_PER_ROW, True, known["returns"]),
    }


def first_join_rows(second: str) -> int:
    """Rows out of ``orders JOIN <second>``, from the engine's own fractions.

    One order in five has an EMEA customer. A damaged return is on exactly one
    order, and the query keeps 3 of the 36 months of orders, so one damaged
    return in twelve finds its order."""
    if second == "customers":
        return rows_moved_m(ORDERS) * M_ROWS * CUSTOMERS.keep_num // CUSTOMERS.keep_den
    return rows_kept_by_engine_m(RETURNS) * M_ROWS * ORDERS.keep_num // ORDERS.keep_den


def final_rows() -> int:
    """Rows out of the three-way join, whichever order produced them."""
    return first_join_rows("returns") * CUSTOMERS.keep_num // CUSTOMERS.keep_den


# --- the arithmetic -----------------------------------------------------------


def partitioned_net(probe: int, build: int, workers: int) -> Fraction:
    return Fraction(workers - 1, workers) * (probe + build)


def broadcast_net(build: int, workers: int) -> Fraction:
    return Fraction((workers - 1) * build)


def break_even_build(probe: int, workers: int) -> Fraction:
    """Lemma 1: broadcast sends less exactly when the build side is under this."""
    return Fraction(probe, workers - 1)


def hash_table_bytes(rows: int, wire_bytes: int) -> int:
    return rows * (wire_bytes + HASH_OVERHEAD_BYTES)


def build_per_worker(distribution: Distribution, table: int, workers: int,
                     hot_share: Fraction | None = None) -> Fraction:
    """A broadcast holds the whole table on each worker. A partitioned join
    holds the hottest worker's share: ``1/W`` with no skew, never less."""
    if distribution == "broadcast":
        return Fraction(table)
    share = Fraction(1, workers) if hot_share is None else Fraction(hot_share)
    if not Fraction(1, workers) <= share <= 1:
        raise ValueError("the hottest worker holds between 1/W and all of the build side")
    return table * share


def spill_passes(build: Fraction | int, memory: int, fanout: int = SPILL_FANOUT) -> int:
    """Lemma 3: the least ``p`` with ``build <= memory * fanout**p``."""
    if memory <= 0 or fanout < 2:
        raise ValueError("memory must be positive and the fan-out at least 2")
    p = 0
    while build > memory * fanout**p:
        p += 1
    return p


def broadcast_row_limit(memory: int, wire_bytes: int) -> int:
    """Most build rows whose hash table one worker's memory holds."""
    return memory // (wire_bytes + HASH_OVERHEAD_BYTES)


# --- plans --------------------------------------------------------------------


@dataclass(frozen=True)
class Step:
    """One join of a plan."""

    build: str
    probe: str
    distribution: Distribution
    probe_rows: int
    build_rows: int
    build_wire_bytes: int
    out_rows: int
    net_bytes: Fraction
    build_bytes_per_worker: Fraction
    spill_passes: int
    spill_io_bytes: int


@dataclass(frozen=True)
class Plan:
    id: str
    order: tuple[str, str, str]
    steps: tuple[Step, Step]
    intermediate_rows: int
    intermediate_bytes: int
    net_bytes: Fraction
    probe_rows: int
    peak_mem_per_worker: Fraction

    @property
    def distributions(self) -> tuple[Distribution, Distribution]:
        return (self.steps[0].distribution, self.steps[1].distribution)


ORDERS_OF_JOIN: tuple[tuple[str, str, str], ...] = (
    ("orders", "customers", "returns"),   # P1, as the SQL is written
    ("orders", "returns", "customers"),   # P2, the more selective join first
)
WRITTEN_ORDER = ORDERS_OF_JOIN[0]


def plan_id(order: tuple[str, ...], d1: Distribution, d2: Distribution) -> str:
    return f"P{ORDERS_OF_JOIN.index(tuple(order)) + 1}-{d1}-{d2}"  # type: ignore[arg-type]


def _step(left: tuple[str, int, int], right: tuple[str, int, int], out_rows: int,
          distribution: Distribution, workers: int, memory: int,
          hot_share: Fraction | None, right_builds: bool) -> Step:
    """``left`` and ``right`` are (name, rows, bytes per row). The build side is
    the right-hand input in syntactic order, else the one with fewer bytes."""
    smaller_is_right = right[1] * right[2] <= left[1] * left[2]
    build, probe = (right, left) if (right_builds or smaller_is_right) else (left, right)
    b_size, p_size = build[1] * build[2], probe[1] * probe[2]
    net = (broadcast_net(b_size, workers) if distribution == "broadcast"
           else partitioned_net(p_size, b_size, workers))
    held = build_per_worker(distribution, hash_table_bytes(build[1], build[2]), workers, hot_share)
    passes = spill_passes(held, memory)
    return Step(
        build=build[0], probe=probe[0], distribution=distribution,
        probe_rows=probe[1], build_rows=build[1], build_wire_bytes=b_size,
        out_rows=out_rows, net_bytes=net, build_bytes_per_worker=held,
        spill_passes=passes, spill_io_bytes=2 * passes * (p_size + b_size),
    )


def make_plan(order: tuple[str, str, str], d1: Distribution, d2: Distribution, *,
              workers: int = WORKER_COUNT, memory: int = MEMORY_PER_NODE_BYTES,
              hot_share: Fraction | None = None, syntactic: bool = False) -> Plan:
    rel = relations()
    first, second, third = (rel[name] for name in order)
    mid_rows = first_join_rows(second.id)
    one = _step((first.id, first.rows, first.wire_bytes),
                (second.id, second.rows, second.wire_bytes),
                mid_rows, d1, workers, memory, hot_share, syntactic)
    two = _step(("intermediate", mid_rows, INTERMEDIATE_BYTES_PER_ROW),
                (third.id, third.rows, third.wire_bytes),
                final_rows(), d2, workers, memory, hot_share, syntactic)
    return Plan(
        id=plan_id(order, d1, d2),
        order=order,
        steps=(one, two),
        intermediate_rows=mid_rows,
        intermediate_bytes=mid_rows * INTERMEDIATE_BYTES_PER_ROW,
        net_bytes=one.net_bytes + two.net_bytes,
        probe_rows=one.probe_rows + two.probe_rows,
        peak_mem_per_worker=one.build_bytes_per_worker + two.build_bytes_per_worker,
    )


def enumerate_plans(**kw) -> list[Plan]:
    """The eight plans: two orders by four pairs of distributions."""
    return [make_plan(order, d1, d2, **kw)
            for order in ORDERS_OF_JOIN for d1 in DISTRIBUTIONS for d2 in DISTRIBUTIONS]


def allowed(plan: Plan, cap_bytes: int) -> bool:
    """A broadcast is only planned for a build side within the cap."""
    return all(s.distribution == "partitioned" or s.build_wire_bytes <= cap_bytes
               for s in plan.steps)


def fits(plan: Plan, memory: int) -> bool:
    return plan.peak_mem_per_worker <= memory


def _cheapest(plans: list[Plan], cap_bytes: int, memory: int) -> Plan:
    """Fewest bytes on the wire among the plans the cap allows and memory holds;
    ties go to less memory, then fewer probe rows. If none fits, the plan that
    needs the least memory. The all-partitioned plans are always allowed, so the
    pool is never empty."""
    pool = [p for p in plans if allowed(p, cap_bytes)]
    fitting = [p for p in pool if fits(p, memory)]
    if fitting:
        return min(fitting, key=lambda p: (p.net_bytes, p.peak_mem_per_worker, p.probe_rows))
    return min(pool, key=lambda p: (p.peak_mem_per_worker, p.net_bytes, p.probe_rows))


def cost_choice(cap_bytes: int, memory: int, **kw) -> Plan:
    """What a planner with statistics on every table picks."""
    return _cheapest(enumerate_plans(memory=memory, **kw), cap_bytes, memory)


def syntactic_choice(stats: dict[str, bool], cap_bytes: int, memory: int, **kw) -> Plan:
    """The written order, right-hand table as the build side. A join whose
    inputs all have statistics may take either distribution; one that touches a
    table without them is partitioned."""
    known = {**DEFAULT_STATS, **stats}
    first_known = known[WRITTEN_ORDER[0]] and known[WRITTEN_ORDER[1]]
    second_known = first_known and known[WRITTEN_ORDER[2]]
    one: tuple[Distribution, ...] = DISTRIBUTIONS if first_known else ("partitioned",)
    two: tuple[Distribution, ...] = DISTRIBUTIONS if second_known else ("partitioned",)
    plans = [make_plan(WRITTEN_ORDER, d1, d2, memory=memory, syntactic=True, **kw)
             for d1 in one for d2 in two]
    return _cheapest(plans, cap_bytes, memory)


def choose(stats: dict[str, bool] | None = None, cap_bytes: int = BROADCAST_CAP_MB * MB,
           memory: int = MEMORY_PER_NODE_BYTES, **kw) -> tuple[Plan, Plan, str]:
    """``(the plan that runs, the plan full knowledge would pick, chosen by)``."""
    known = {**DEFAULT_STATS, **(stats or {})}
    best = cost_choice(cap_bytes, memory, **kw)
    if all(known.values()):
        return best, best, "cost"
    return syntactic_choice(known, cap_bytes, memory, **kw), best, "syntactic"


# --- what the wire carries ----------------------------------------------------


class RelationOut(CamelModel):
    id: str
    label: str
    rows_m: int
    bytes_per_row: int
    width_is_estimate: bool
    gb: float
    has_stats: bool
    over_default_cap: bool


class StepOut(CamelModel):
    build: str
    probe: str
    distribution: Distribution
    probe_rows_m: int
    build_rows_m: int
    build_gb: float
    out_rows_m: int
    net_gb: float
    build_gb_per_worker: float
    spill_passes: int
    spill_io_gb: float


class PlanOut(CamelModel):
    id: str
    order: list[str]
    join_order: str
    join_distribution: list[Distribution]
    steps: list[StepOut]
    intermediate_rows_m: int
    intermediate_gb: float
    shuffled_gb: float
    probe_rows_m: int
    peak_gb_per_worker: float
    allowed: bool
    fits: bool
    ran: bool
    best: bool


class Preset(CamelModel):
    """One setting of the three switches and what it chooses. ``allowed`` and
    ``fitting`` list plan ids; ``spill_passes`` is per plan, per join."""

    returns_stats: bool
    broadcast_cap_mb: int
    per_node_memory_gb: float
    chosen_by: Literal["cost", "syntactic"]
    ran: str
    best: str
    ran_gb: float
    best_gb: float
    gap_gb: float
    allowed: list[str]
    fitting: list[str]
    spill_passes: dict[str, list[int]]


class SourceRef(CamelModel):
    label: str
    url: str


class JoinsResponse(CamelModel):
    workers: int
    returns_stats: bool
    broadcast_cap_mb: int
    per_node_memory_gb: float
    heap_gb: float
    hash_overhead_bytes: int
    spill_fanout: int
    relations: list[RelationOut]
    plans: list[PlanOut]
    chosen_by: Literal["cost", "syntactic"]
    ran: str
    best: str
    gap_gb: float
    joined_rows_m: int
    break_even_build_gb: float
    broadcast_row_limit_m: int
    presets: list[Preset]
    estimates: list[str]
    note: str
    sources: list[SourceRef]


NOTE = L(
    novice=(
        "Three tables have to be matched, two at a time, so the engine must "
        "pick which pair goes first. The first match makes a temporary table, "
        "and the next match has to work through all of it. Matching orders "
        "with customers first leaves 400 million rows. Matching orders with "
        "the damaged returns first leaves 5 million, because few orders had a "
        "damaged return. To see which is smaller before running anything, the "
        "engine needs row counts for each table, called statistics. Nobody has "
        "collected them for the CSV files, so the engine cannot compare and "
        "keeps the order the query was written in, which is the larger one. "
        "The row sizes, the memory per server and the cost of a lookup table "
        "are made-up examples; the engine's rules are from its documentation."
    ),
    standard=(
        "A three-way join runs as two joins, and the first one's output is the "
        "second one's input. Joining orders to customers first leaves 400 "
        "million rows; joining orders to the damaged returns first leaves 5 "
        "million. Trino picks the cheaper order from table statistics, and "
        "when a table has none it keeps the written order, with the right-hand "
        "table of each join as the build side and a partitioned join where it "
        "cannot cost a broadcast. The CSV table was written by another system "
        "and has no statistics until someone runs ANALYZE on it. Separately, a "
        "build side over join_max_broadcast_table_size, 100 MB by default, is "
        "never broadcast, so under defaults both orders re-deal the 48 GB of "
        "orders. Row widths after projection, the hash overhead, the heap, the "
        "spill fan-out and choosing by bytes on the wire alone are estimates. "
        "Dynamic filtering is not modelled, and nothing here is a time."
    ),
    expert=(
        "No stats on one table: AUTOMATIC falls back to ELIMINATE_CROSS_JOINS, "
        "written order, right side builds, partitioned where no cost exists. "
        "Stats on all: least net bytes within the broadcast cap and "
        "query.max-memory-per-node. Net: (W-1)/W x (probe + build) or "
        "(W-1) x build. Widths, hash overhead, heap and fan-out estimated; no "
        "dynamic filtering."
    ),
)

ESTIMATES = [
    f"A returns row is {NARROW_RETURNS_BYTES_PER_ROW} B after projection (order_id only). "
    f"The panel on what the join moves keeps the {RETURNS.moved_bytes_per_row} B row as it arrived, so its totals are larger.",
    f"A joined row is {INTERMEDIATE_BYTES_PER_ROW} B.",
    f"A hash table costs {HASH_OVERHEAD_BYTES} B a row on top of the row.",
    f"A worker's heap is {HEAP_GB:g} GB, so Trino's default of 30% gives {MEMORY_LIMIT_GB:g} GB a query per worker.",
    f"A spill pass splits the build side {SPILL_FANOUT} ways, and the pass count is the textbook "
    "Grace hash join's. Trino's own spill is one level and off by default, so a plan that does "
    "not fit is killed unless spill is turned on, and one that needs two passes fails either way.",
    "Rows start evenly spread over the workers, and the planner here chooses by bytes on the wire alone.",
    "The join selectivities (one order in five, one damaged return in twelve) are the trace's own illustrative figures.",
]

#: The switch settings the page offers, answered ahead of time so a hosted
#: copy with no backend can show every one of them.
PRESET_CAPS_MB = (BROADCAST_CAP_MB, 2000)
PRESET_MEMORY_GB = (MEMORY_LIMIT_GB, 1.0, 0.25)


def _gb(x: Fraction | int) -> float:
    return round(float(Fraction(x) / GB), 3)


def _preset(returns_stats: bool, cap_mb: int, memory_gb: float) -> Preset:
    cap, memory = cap_mb * MB, round(memory_gb * 1000) * MB
    ran, best, by = choose({"returns": returns_stats}, cap, memory)
    plans = enumerate_plans(memory=memory)
    return Preset(
        returns_stats=returns_stats,
        broadcast_cap_mb=cap_mb,
        per_node_memory_gb=memory_gb,
        chosen_by=by,  # type: ignore[arg-type]
        ran=ran.id,
        best=best.id,
        ran_gb=_gb(ran.net_bytes),
        best_gb=_gb(best.net_bytes),
        gap_gb=_gb(ran.net_bytes - best.net_bytes),
        allowed=[p.id for p in plans if allowed(p, cap)],
        fitting=[p.id for p in plans if fits(p, memory)],
        spill_passes={p.id: [s.spill_passes for s in p.steps] for p in plans},
    )


def _plan_out(p: Plan, cap: int, memory: int, ran: Plan, best: Plan) -> PlanOut:
    return PlanOut(
        id=p.id,
        order=list(p.order),
        join_order=f"({p.order[0]} + {p.order[1]}), then {p.order[2]}",
        join_distribution=list(p.distributions),
        steps=[
            StepOut(
                build=s.build, probe=s.probe, distribution=s.distribution,
                probe_rows_m=s.probe_rows // M_ROWS, build_rows_m=s.build_rows // M_ROWS,
                build_gb=_gb(s.build_wire_bytes), out_rows_m=s.out_rows // M_ROWS,
                net_gb=_gb(s.net_bytes), build_gb_per_worker=_gb(s.build_bytes_per_worker),
                spill_passes=s.spill_passes, spill_io_gb=_gb(s.spill_io_bytes),
            )
            for s in p.steps
        ],
        intermediate_rows_m=p.intermediate_rows // M_ROWS,
        intermediate_gb=_gb(p.intermediate_bytes),
        shuffled_gb=_gb(p.net_bytes),
        probe_rows_m=p.probe_rows // M_ROWS,
        peak_gb_per_worker=_gb(p.peak_mem_per_worker),
        allowed=allowed(p, cap),
        fits=fits(p, memory),
        ran=p.id == ran.id,
        best=p.id == best.id,
    )


def answer(returns_stats: bool = DEFAULT_STATS["returns"],
           broadcast_cap_mb: int = BROADCAST_CAP_MB,
           per_node_memory_gb: float = MEMORY_LIMIT_GB) -> JoinsResponse:
    """The eight plans under the settings asked for, and every preset."""
    cap, memory = broadcast_cap_mb * MB, round(per_node_memory_gb * 1000) * MB
    stats = {"returns": returns_stats}
    ran, best, by = choose(stats, cap, memory)
    rel = relations(stats)
    table = enumerate_plans(memory=memory)
    # The plan that ran in written order keeps the right-hand table as its
    # build side; for P1 that is also the smaller side, so its row is the same.
    table = [ran if p.id == ran.id else p for p in table]
    return JoinsResponse(
        workers=WORKER_COUNT,
        returns_stats=returns_stats,
        broadcast_cap_mb=broadcast_cap_mb,
        per_node_memory_gb=per_node_memory_gb,
        heap_gb=HEAP_GB,
        hash_overhead_bytes=HASH_OVERHEAD_BYTES,
        spill_fanout=SPILL_FANOUT,
        relations=[
            RelationOut(
                id=r.id, label=r.label, rows_m=r.rows // M_ROWS, bytes_per_row=r.wire_bytes,
                width_is_estimate=r.width_is_estimate, gb=_gb(r.size), has_stats=r.has_stats,
                over_default_cap=r.size > BROADCAST_CAP_MB * MB,
            )
            for r in rel.values()
        ],
        plans=[_plan_out(p, cap, memory, ran, best) for p in table],
        chosen_by=by,  # type: ignore[arg-type]
        ran=ran.id,
        best=best.id,
        gap_gb=_gb(ran.net_bytes - best.net_bytes),
        joined_rows_m=ROWS_JOINED_M,
        break_even_build_gb=_gb(break_even_build(rel["orders"].size, WORKER_COUNT)),
        broadcast_row_limit_m=broadcast_row_limit(memory, rel["returns"].wire_bytes) // M_ROWS,
        presets=[
            _preset(s, c, m)
            for m in PRESET_MEMORY_GB for c in PRESET_CAPS_MB for s in (False, True)
        ],
        estimates=ESTIMATES,
        note=NOTE,
        sources=[SourceRef(label=label, url=url) for label, url in SOURCE_REFS],
    )
