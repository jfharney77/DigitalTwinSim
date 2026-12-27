"""What the join moves between the workers (TI-069).

Pure arithmetic: no IO, no clock, no randomness. The query trace counts bytes
from the sources to the engine and stops there. The joins then move rows again,
from worker to worker, and how much depends on the join distribution:

* **partitioned** (repartition both sides by join key): each row already sits on
  one of ``W`` workers and ``(W-1)/W`` of them belong somewhere else, so the
  network carries ``(W-1)/W * (probe + build)`` and each worker hashes
  ``build / W``;
* **broadcast** (copy the build side to everyone): each worker is sent the part
  of the build side it does not already hold, ``(W-1) * build`` in all, and
  hashes the whole of it.

So broadcast sends less exactly when ``W * build < probe + build``. The plan
names and the 100 MB cap on a broadcast table are Trino's. Row widths after the
first join, the worker heap and an even starting spread are assumptions.

One join order is shown (orders with customers, then returns). A real optimizer
chooses the order itself. Dynamic filtering is not modelled.
"""

from __future__ import annotations

from typing import Literal

from twinkit.models import CamelModel

from .engine import CUSTOMERS, ORDERS, RETURNS, SOURCES, WORKER_COUNT, moved_mb, rows_moved_m
from .leveling import L

Plan = Literal["partitioned", "broadcast"]
PLANS: tuple[Plan, ...] = ("partitioned", "broadcast")

#: Assumption: bytes per row of orders joined to customers.
INTERMEDIATE_BYTES_PER_ROW = 32
#: Assumption: bytes per row of the returns if only ``order_id`` were kept.
NARROW_RETURNS_BYTES_PER_ROW = 8
#: Assumption: the Java heap of one worker.
HEAP_GB = 64.0
#: Trino's documented default for ``query.max-memory-per-node``: 30% of heap.
MEMORY_LIMIT_GB = round(HEAP_GB * 0.30, 1)
#: Trino's documented default for ``join-max-broadcast-table-size``.
BROADCAST_CAP_GB = 0.1

SOURCE_REFS = (
    ("Trino documentation, Cost-based optimizations (join distribution)",
     "https://trino.io/docs/current/optimizer/cost-based-optimizations.html"),
    ("Trino documentation, General properties (join-distribution-type)",
     "https://trino.io/docs/current/admin/properties-general.html"),
    ("Trino documentation, Resource management properties (query.max-memory-per-node)",
     "https://trino.io/docs/current/admin/properties-resource-management.html"),
)


# --- the arithmetic ----------------------------------------------------------


def partitioned_sent(probe_gb: float, build_gb: float, workers: int = WORKER_COUNT) -> float:
    return (workers - 1) / workers * (probe_gb + build_gb)


def broadcast_sent(build_gb: float, workers: int = WORKER_COUNT) -> float:
    return (workers - 1) * build_gb


def memory_per_worker(plan: Plan, build_gb: float, workers: int = WORKER_COUNT) -> float:
    return build_gb if plan == "broadcast" else build_gb / workers


def orders_after_first_join_m() -> int:
    """Every order moved, thinned by the share of customers that survived."""
    return rows_moved_m(ORDERS) * CUSTOMERS.keep_num // CUSTOMERS.keep_den


def returns_damaged_m() -> int:
    return rows_moved_m(RETURNS) * RETURNS.engine_keep_num // RETURNS.engine_keep_den


def join_inputs() -> list[dict]:
    """The two joins' inputs, from the trace's own source sizes. The build
    (broadcast) side is the smaller one."""
    return [
        dict(
            id="customers",
            title="Join 1: orders with customers",
            probe_label="filtered orders",
            probe_rows_m=rows_moved_m(ORDERS),
            probe_bytes_per_row=ORDERS.moved_bytes_per_row,
            probe_gb=moved_mb(ORDERS) / 1000,
            build_label="filtered customers",
            build_rows_m=rows_moved_m(CUSTOMERS),
            build_bytes_per_row=CUSTOMERS.moved_bytes_per_row,
            build_gb=moved_mb(CUSTOMERS) / 1000,
        ),
        dict(
            id="returns",
            title="Join 2: that result with the damaged returns",
            probe_label="orders joined to customers (estimate)",
            probe_rows_m=orders_after_first_join_m(),
            probe_bytes_per_row=INTERMEDIATE_BYTES_PER_ROW,
            probe_gb=orders_after_first_join_m() * INTERMEDIATE_BYTES_PER_ROW / 1000,
            build_label="damaged returns",
            build_rows_m=returns_damaged_m(),
            build_bytes_per_row=RETURNS.moved_bytes_per_row,
            build_gb=returns_damaged_m() * RETURNS.moved_bytes_per_row / 1000,
        ),
    ]


# --- what the wire carries ----------------------------------------------------


class PlanOption(CamelModel):
    plan: Plan
    sent_gb: float
    memory_per_worker_gb: float
    fits: bool


class JoinExchange(CamelModel):
    id: str
    title: str
    probe_label: str
    probe_rows_m: int
    probe_bytes_per_row: int
    probe_gb: float
    build_label: str
    build_rows_m: int
    build_bytes_per_row: int
    build_gb: float
    options: list[PlanOption]
    requested: Plan
    used: Plan
    refused: bool
    over_broadcast_cap: bool


class SourceRef(CamelModel):
    label: str
    url: str


class ExchangeResponse(CamelModel):
    workers: int
    memory_limit_gb: float
    heap_gb: float
    broadcast_cap_gb: float
    joins: list[JoinExchange]
    moved_from_sources_gb: float
    moved_between_workers_gb: float
    fits: bool
    projection_note: str
    note: str
    sources: list[SourceRef]


NOTE = L(
    novice=(
        "To match rows from two tables, the matching rows have to be on the "
        "same worker server. There are two ways to arrange that. One is to "
        "deal both tables out by the value they are matched on, so most rows "
        "change servers. The other is to give every server a full copy of the "
        "smaller table and leave the big one where it is. The copy is cheap "
        "when the small table is very small, and it has to fit in each "
        "server's memory. Out of the box the engine only copies tables under "
        "100 MB, so here it deals both out unless someone changes that "
        "setting. The row sizes after the first match and the server's memory "
        "are made-up examples."
    ),
    standard=(
        "A join needs matching rows on the same worker. A partitioned join "
        "re-deals both sides by join key; a broadcast join copies the build "
        "(smaller) side to every worker and leaves the other where it is, "
        "which sends less only when the build side times the worker count is "
        "smaller than both sides together, and needs the whole build side in "
        "each worker's memory. Trino's join_distribution_type is AUTOMATIC by "
        "default, and join_max_broadcast_table_size caps a broadcast table at "
        "100 MB, so the default shown here is partitioned for both joins; "
        "broadcasting these tables means raising that cap. The engine also "
        "chooses the join order; one order is shown. The width of the joined "
        "rows and the worker heap are assumptions, rows are assumed to start "
        "evenly spread, and dynamic filtering is not modelled."
    ),
    expert=(
        "Partitioned: (W-1)/W x (probe + build) sent, build/W hashed. "
        "Broadcast: (W-1) x build sent, build hashed per worker; wins iff "
        "W x build < probe + build. AUTOMATIC with the 100MB broadcast cap "
        "gives partitioned here. Heap, intermediate width and even spread "
        "assumed; no dynamic filtering."
    ),
)


def _r(x: float) -> float:
    return round(x, 3)


def answer(
    requested: dict[str, Plan] | None = None,
    limit_gb: float = MEMORY_LIMIT_GB,
    workers: int = WORKER_COUNT,
) -> ExchangeResponse:
    """Both plans for both joins, and the total for the plans asked for. A plan
    not asked for is partitioned; a broadcast over the limit is refused and the
    join runs partitioned instead."""
    requested = requested or {}
    joins = []
    for j in join_inputs():
        probe, build = j["probe_gb"], j["build_gb"]
        sent = {
            "partitioned": partitioned_sent(probe, build, workers),
            "broadcast": broadcast_sent(build, workers),
        }
        options = {
            p: PlanOption(
                plan=p,
                sent_gb=_r(sent[p]),
                memory_per_worker_gb=_r(memory_per_worker(p, build, workers)),
                fits=memory_per_worker(p, build, workers) <= limit_gb,
            )
            for p in PLANS
        }
        want: Plan = requested.get(j["id"], "partitioned")
        refused = want == "broadcast" and not options["broadcast"].fits
        joins.append(JoinExchange(
            **j,
            options=list(options.values()),
            requested=want,
            used="partitioned" if refused else want,
            refused=refused,
            over_broadcast_cap=build > BROADCAST_CAP_GB,
        ))
    used = [next(o for o in j.options if o.plan == j.used) for j in joins]

    second = join_inputs()[1]
    narrow = second["build_rows_m"] * NARROW_RETURNS_BYTES_PER_ROW / 1000
    return ExchangeResponse(
        workers=workers,
        memory_limit_gb=limit_gb,
        heap_gb=HEAP_GB,
        broadcast_cap_gb=BROADCAST_CAP_GB,
        joins=joins,
        moved_from_sources_gb=sum(moved_mb(s) for s in SOURCES) / 1000,
        moved_between_workers_gb=_r(sum(o.sent_gb for o in used)),
        fits=all(o.fits for o in used),
        projection_note=(
            f"Join 2 depends on the width kept. It uses {second['build_bytes_per_row']} B a "
            f"returns row, as they arrived. Keeping only order_id, about "
            f"{NARROW_RETURNS_BYTES_PER_ROW} B (an assumption), the build side is "
            f"{narrow:g} GB: broadcast would send {broadcast_sent(narrow, workers):.2f} GB "
            f"and partitioned {partitioned_sent(second['probe_gb'], narrow, workers):.2f} GB."
        ),
        note=NOTE,
        sources=[SourceRef(label=l, url=u) for l, u in SOURCE_REFS],
    )
