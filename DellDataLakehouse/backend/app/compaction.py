"""When to compact the streaming-fed Iceberg table (DCI-185).

Pure arithmetic: no IO, no clock, no randomness. Nothing here touches the
query trace; it is the question the trace leaves out, what the table's file
layout costs between maintenance runs.

Small files arrive in the newest partition at ``r`` per hour. ``q`` queries
arrive per hour and a share ``f`` of them read that partition. Each extra file
costs ``c`` worker-seconds to plan and open. Rewriting the partition into large
files costs ``K`` worker-seconds. With one rewrite every ``T`` hours the file
count climbs from 0 to ``r*T``, so a query that reads the partition pays
``c*r*T/2`` extra on average, and per hour::

    J(T) = K/T + a*T/2        a = q * f * c * r

``J`` is convex with its minimum at ``T* = sqrt(2K/a)``, where ``K/T*`` and
``a*T*/2`` are equal and ``J = sqrt(2Ka)``. This is the economic order
quantity rule.

The optimum minimises worker time, not anyone's waiting: a limit on the extra
seconds a query may wait is a separate bound on ``T`` (:func:`latency_cap`).
Every rate is an estimate. Two things are left out: a rewrite that runs on the
query workers slows queries while it runs (put that in ``K``, which lengthens
``T*``), and position-delete files and manifests pile up at their own rates.

The operations are Iceberg's "Compact data files" (``rewriteDataFiles``) and
"Rewrite manifests", and ``ALTER TABLE ... EXECUTE optimize`` in Trino's
Iceberg connector.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from twinkit.models import CamelModel


@dataclass(frozen=True)
class TableLoad:
    files_per_h: float = 240.0       # a commit a minute, four files each
    queries_per_h: float = 120.0
    hot_share: float = 0.8           # share of queries reading the new files
    cost_per_file_s: float = 0.02    # worker-seconds per extra file per query
    compaction_cost_s: float = 600.0  # worker-seconds per rewrite

    @property
    def a(self) -> float:
        return self.queries_per_h * self.hot_share * self.cost_per_file_s * self.files_per_h


#: The worked case on screen. All estimates.
DEFAULT_LOAD = TableLoad()
#: The extra wait, seconds, a query is allowed on average.
MAX_EXTRA_S = 2.0
#: The intervals the table shows, hours (the optimum is added).
ROW_HOURS = (0.25, 0.5, 1.0, 2.0, 4.0, 24.0)

SOURCES = (
    ("Apache Iceberg documentation, Maintenance",
     "https://iceberg.apache.org/docs/latest/maintenance/"),
    ("Trino documentation, Iceberg connector (ALTER TABLE EXECUTE optimize)",
     "https://trino.io/docs/current/connector/iceberg.html"),
)


def cost_per_hour(T_h: float, load: TableLoad = DEFAULT_LOAD) -> float:
    if T_h <= 0:
        raise ValueError("the interval must be positive")
    return load.compaction_cost_s / T_h + load.a * T_h / 2


def optimum(load: TableLoad = DEFAULT_LOAD) -> tuple[float, float]:
    """(T* in hours, J(T*) in worker-seconds per hour)."""
    if load.a <= 0 or load.compaction_cost_s <= 0:
        raise ValueError("no interior optimum without both a file cost and a rewrite cost")
    return (math.sqrt(2 * load.compaction_cost_s / load.a),
            math.sqrt(2 * load.compaction_cost_s * load.a))


def mean_extra_s(T_h: float, load: TableLoad = DEFAULT_LOAD) -> float:
    """Extra seconds per query that reads the new partition, averaged over T."""
    return load.cost_per_file_s * load.files_per_h * T_h / 2


def latency_cap(load: TableLoad = DEFAULT_LOAD, max_extra_s: float = MAX_EXTRA_S) -> float:
    """The longest interval, hours, whose mean extra wait is within the limit."""
    return max_extra_s / (load.cost_per_file_s * load.files_per_h / 2)


def sawtooth(load: TableLoad, T_h: float, hours: float, step_min: float = 6.0) -> list[int]:
    """Small files in the partition, sampled every ``step_min`` minutes. A
    sample that falls on a rewrite reads 0."""
    out = []
    for i in range(int(round(hours * 60 / step_min)) + 1):
        since = (i * step_min / 60.0) % T_h
        if math.isclose(since, T_h, abs_tol=1e-9):
            since = 0.0
        out.append(int(round(load.files_per_h * since)))
    return out


# --- what the wire carries ----------------------------------------------------


class IntervalRow(CamelModel):
    interval_h: float
    cost_per_hour_s: float
    peak_files: int
    mean_extra_s: float
    is_optimum: bool = False


class CurvePoint(CamelModel):
    interval_h: float
    cost_per_hour_s: float


class SourceRef(CamelModel):
    label: str
    url: str


class CompactionResponse(CamelModel):
    files_per_h: float
    queries_per_h: float
    hot_share: float
    cost_per_file_s: float
    compaction_cost_s: float
    interval_h: float
    cost_per_hour_s: float
    peak_files: int
    mean_files: int
    mean_extra_s: float
    optimum_h: float
    optimum_cost_per_hour_s: float
    max_extra_s: float
    latency_cap_h: float
    within_cap: bool
    rows: list[IntervalRow]
    curve: list[CurvePoint]
    sawtooth_step_min: float
    sawtooth: list[int]
    ledger_note: str
    note: str
    sources: list[SourceRef]


def answer(load: TableLoad = DEFAULT_LOAD, interval_h: float | None = None,
           note: str = "") -> CompactionResponse:
    """Everything the panel draws. ``interval_h`` defaults to the optimum."""
    best, best_cost = optimum(load)
    T = best if interval_h is None else interval_h

    def row(t: float, opt: bool = False) -> IntervalRow:
        return IntervalRow(
            interval_h=round(t, 4),
            cost_per_hour_s=round(cost_per_hour(t, load), 1),
            peak_files=int(round(load.files_per_h * t)),
            mean_extra_s=round(mean_extra_s(t, load), 2),
            is_optimum=opt,
        )

    rows = sorted([row(t) for t in ROW_HOURS] + [row(best, True)], key=lambda r: r.interval_h)
    peak = int(round(load.files_per_h * T))
    mean = int(round(load.files_per_h * T / 2))
    return CompactionResponse(
        files_per_h=load.files_per_h,
        queries_per_h=load.queries_per_h,
        hot_share=load.hot_share,
        cost_per_file_s=load.cost_per_file_s,
        compaction_cost_s=load.compaction_cost_s,
        interval_h=round(T, 4),
        cost_per_hour_s=round(cost_per_hour(T, load), 1),
        peak_files=peak,
        mean_files=mean,
        mean_extra_s=round(mean_extra_s(T, load), 2),
        optimum_h=round(best, 4),
        optimum_cost_per_hour_s=round(best_cost, 1),
        max_extra_s=MAX_EXTRA_S,
        latency_cap_h=round(latency_cap(load), 4),
        within_cap=T <= latency_cap(load) + 1e-9,
        rows=rows,
        # 15 minutes to 6 hours, every 7.5 minutes.
        curve=[CurvePoint(interval_h=h / 8, cost_per_hour_s=round(cost_per_hour(h / 8, load), 1))
               for h in range(2, 49)],
        sawtooth_step_min=6.0,
        sawtooth=sawtooth(load, T, 12.0),
        ledger_note=(
            f"if it reads the new partition, it also opens {mean:,} small files "
            f"on average and {peak:,} just before a rewrite"
        ),
        note=note,
        sources=[SourceRef(label=l, url=u) for l, u in SOURCES],
    )
