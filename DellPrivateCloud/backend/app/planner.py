"""Pure growth planner: the same demand bought two ways (DCI-170).

The trace says in words that a hyperconverged estate asked for storage alone
would end up owning compute it does not need. This module counts it. Demand
for cores and capacity grows at its own rate each year; a hyperconverged
estate buys nodes that carry both in a fixed ratio (after filling any spare
drive bays), and a disaggregated estate buys servers and storage increments
separately. Nothing is ever sold back.

Units are counted, not money. Same purity rule as ``engine.py``: no FastAPI,
no IO, no clock. Demand is kept exact (``Fraction``) for every purchase and
rounded only for display, so a node is never bought because of float dust.
"""

from __future__ import annotations

from fractions import Fraction
from math import ceil

from pydantic import Field

from twinkit.models import CamelModel

from .engine import simulate

_POOLED = next(s for s in simulate() if s.phase == "pools")

#: The twin's own day-one estate, read from the trace.
SERVERS_NOW: int = _POOLED.compute_units
TB_NOW: float = float(_POOLED.storage_tb)

# The twin's server has no core count, so these two are estimates.
CORES_PER_SERVER = 64
STORAGE_INCREMENT_TB = 50.0

MAX_GROWTH = 1.0


class GrowthPlan(CamelModel):
    years: int = Field(5, ge=1, le=10)
    cores_now: int = Field(SERVERS_NOW * CORES_PER_SERVER, ge=1, le=1_000_000)
    tb_now: float = Field(TB_NOW, gt=0, le=1_000_000)
    cores_growth: float = Field(0.10, ge=0, le=MAX_GROWTH)   # fraction a year
    tb_growth: float = Field(0.35, ge=0, le=MAX_GROWTH)      # fraction a year
    cores_per_server: int = Field(CORES_PER_SERVER, ge=1, le=1024)
    #: Usable TB a new hyperconverged node brings; None means the day-one ratio.
    hci_tb_per_node: float | None = Field(None, gt=0, le=10_000)
    #: 1.0 = no spare drive bays; 2.0 = bays can double a node's storage.
    hci_bay_headroom: float = Field(1.0, ge=1.0, le=8.0)
    storage_increment_tb: float = Field(STORAGE_INCREMENT_TB, gt=0, le=10_000)


class YearRow(CamelModel):
    year: int
    cores_needed: int
    tb_needed: int
    hci_nodes: int
    hci_cores: int
    hci_tb: float
    hci_idle_cores: int
    hci_idle_tb: float
    #: Storage, not compute, set the node count: the bays have nothing left.
    hci_bays_full: bool
    #: At least one whole node was bought for one resource and strands the other.
    hci_stranded_cores: bool
    hci_stranded_tb: bool
    pools_servers: int
    pools_storage_units: int
    pools_cores: int
    pools_tb: float
    pools_idle_cores: int
    pools_idle_tb: float


class Assumption(CamelModel):
    label: str
    value: str
    basis: str  # "twin" | "estimate"


class PlanResponse(CamelModel):
    inputs: GrowthPlan
    tb_per_node: float
    rows: list[YearRow]
    #: First year a node strands a resource, or None.
    stranding_year: int | None
    #: "cores" (storage growth forces nodes), "storage", or None.
    stranded: str | None
    verdict: str
    assumptions: list[Assumption]
    notes: list[str]


def _exact(x: float) -> Fraction:
    return Fraction(str(x))


def plan_rows(plan: GrowthPlan) -> list[YearRow]:
    cps = plan.cores_per_server
    n0 = ceil(Fraction(plan.cores_now, cps))
    tb_now = _exact(plan.tb_now)
    tb_node = (
        _exact(plan.hci_tb_per_node)
        if plan.hci_tb_per_node is not None
        else tb_now / n0
    )
    headroom = _exact(plan.hci_bay_headroom)
    inc = _exact(plan.storage_increment_tb)

    rows: list[YearRow] = []
    nodes = n0
    hci_tb = max(n0 * tb_node, tb_now)
    servers = n0
    units = ceil(tb_now / inc)

    for year in range(1, plan.years + 1):
        cores = plan.cores_now * (1 + _exact(plan.cores_growth)) ** year
        tb = tb_now * (1 + _exact(plan.tb_growth)) ** year

        for_cores = max(n0, ceil(cores / cps))
        for_tb_full_bays = ceil(tb / (tb_node * headroom))
        for_tb_bare = max(n0, ceil(tb / tb_node))
        nodes = max(nodes, for_cores, for_tb_full_bays)
        # Each node arrives with its base storage; drives are then added into
        # spare bays to the terabyte, which favours the hyperconverged side.
        hci_tb = max(hci_tb, nodes * tb_node, Fraction(ceil(tb)))

        servers = max(servers, ceil(cores / cps))
        units = max(units, ceil(tb / inc))

        rows.append(
            YearRow(
                year=year,
                cores_needed=round(cores),
                tb_needed=round(tb),
                hci_nodes=nodes,
                hci_cores=nodes * cps,
                hci_tb=round(float(hci_tb), 1),
                hci_idle_cores=round(nodes * cps - cores),
                hci_idle_tb=round(float(hci_tb - tb), 1),
                hci_bays_full=for_tb_full_bays > for_cores,
                hci_stranded_cores=nodes > for_cores,
                hci_stranded_tb=nodes > for_tb_bare,
                pools_servers=servers,
                pools_storage_units=units,
                pools_cores=servers * cps,
                pools_tb=round(float(units * inc), 1),
                pools_idle_cores=round(servers * cps - cores),
                pools_idle_tb=round(float(units * inc - tb), 1),
            )
        )
    return rows


def _verdict(rows: list[YearRow], headroom: float) -> tuple[int | None, str | None, str]:
    first = next((r for r in rows if r.hci_stranded_cores or r.hci_stranded_tb), None)
    if first is None:
        return (
            None,
            None,
            f"No capacity is stranded through year {rows[-1].year}: "
            "no hyperconverged node is bought for one resource and leaves the "
            "other idle.",
        )
    if first.hci_stranded_cores:
        why = (
            "the drive bays fill and storage alone forces extra nodes"
            if headroom > 1
            else "there are no spare drive bays, so storage alone forces extra nodes"
        )
        return (
            first.year,
            "cores",
            f"Stranding starts in year {first.year}: {why}, and each one brings "
            "cores nobody asked for.",
        )
    return (
        first.year,
        "storage",
        f"Stranding starts in year {first.year}: compute forces extra nodes, "
        "and each one brings storage nobody asked for.",
    )


NOTES = [
    "Units are counted, not money. Real purchases are lumpy and priced.",
    "A hyperconverged buyer can change node models partway through. That is "
    "itself a way of changing your mind, and it is left out of the count.",
    "VxRail dynamic nodes, which carry no drives, are the hyperconverged "
    "twin's partial answer, and they work by disaggregating.",
]


def plan(inputs: GrowthPlan) -> PlanResponse:
    rows = plan_rows(inputs)
    year, stranded, verdict = _verdict(rows, inputs.hci_bay_headroom)
    n0 = ceil(Fraction(inputs.cores_now, inputs.cores_per_server))
    tb_node = (
        inputs.hci_tb_per_node
        if inputs.hci_tb_per_node is not None
        else inputs.tb_now / n0
    )
    assumptions = [
        Assumption(label="Day-one servers", value=str(SERVERS_NOW), basis="twin"),
        Assumption(label="Day-one storage", value=f"{TB_NOW:g} TB", basis="twin"),
        Assumption(
            label="Cores per server or node",
            value=str(inputs.cores_per_server),
            basis="estimate",
        ),
        Assumption(
            label="Storage per hyperconverged node (day-one ratio)",
            value=f"{tb_node:.2f} TB usable",
            basis="estimate",
        ),
        Assumption(
            label="Storage pool increment",
            value=f"{inputs.storage_increment_tb:g} TB",
            basis="estimate",
        ),
        Assumption(
            label="Spare drive bays",
            value="none"
            if inputs.hci_bay_headroom == 1
            else f"up to {inputs.hci_bay_headroom:g}x a node's storage, "
            "added to the terabyte",
            basis="estimate",
        ),
    ]
    return PlanResponse(
        inputs=inputs,
        tb_per_node=round(float(tb_node), 2),
        rows=rows,
        stranding_year=year,
        stranded=stranded,
        verdict=verdict,
        assumptions=assumptions,
        notes=NOTES,
    )
