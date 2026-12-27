"""The midplane's mates as a wear budget (DCI-254).

The engine already counts mating actions. This module asks which connector
each one was spent on, sets that against a rated number of mating cycles, and
turns a service habit (replacements and reseats per bay per year) into years
until the rating is used up.

Counted: the cycles per connection, read from the trace's own
``mated_connections``, never typed per step. Estimated: the two
internal ratings and the replacement rate. Published: the busbar's 50 cycles,
which a bay pull does not spend. Each ``Rating`` carries the basis that the page shows.

A rating is the number of cycles a connector is tested to, not the cycle at
which it fails, so ``years_to_budget`` is budget spent and not a failure date.
Pure, like the engine: no IO, no clock, no randomness.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import NamedTuple

from .anatomy import INTERNAL
from .leveling import L
from .models import AssembleState, Rating, SourceLink, WearBudget, WearRow

_INTERNAL_IDS = [c.id for c in INTERNAL]

_UQD_SPEC = SourceLink(
    label="Open Compute Project — Universal Quick Disconnect (UQD) Specification, version 2.0.0 (effective September 22, 2026): Table 6, 5,000 coupling cycles minimum for UQD and UQDB",
    url="https://www.opencompute.org/wp-content/uploads/2026/10/OCP-Design-Spec_UQD_v2.0.0.pdf",
)
_MGX_SPEC = SourceLink(
    label="Open Compute Project — MGX rack and trays specification 1.2.0 (NVIDIA, October 2026): section 6.8, the busbar shall withstand 50 cycles of mating and un-mating",
    url="https://www.opencompute.org/wp-content/uploads/2026/10/MGX-Accelerated-Computing-Rack-and-Trays-Specification-1.2.0-Final.pdf",
)

#: The internal connectors a bay pull spends. Neither rating is published:
#: the MGX specification gives no cycle count for the IO connector, and lists
#: the MQD coupling's own specification as a pending OCP contribution.
RATINGS = [
    Rating(
        id="io",
        label="IO connector",
        cycles=200,
        basis="estimate",
        note="A round figure for a high-speed board connector. The MGX 1.2 "
        "specification gives no cycle count for this one.",
    ),
    Rating(
        id="liquid",
        label="liquid quick disconnect",
        cycles=5_000,
        basis="estimate",
        note="Borrowed from a related coupling: OCP's UQD 2.0 specification "
        "asks for at least 5,000 cycles. This tray uses MQD-03 couplings, "
        "whose own specification is not published yet.",
        source=_UQD_SPEC,
    ),
]

#: The one published figure. A bay pull does not spend it: the busbar mate is
#: broken only when the whole tray leaves the rack, so it never binds here.
EDGE_RATING = Rating(
    id="edge",
    label="rack busbar",
    cycles=50,
    basis="source",
    note="Spent only when the whole tray comes out of the rack, not when a "
    "bay is pulled. It is the lowest figure here, so pulling the tray is the "
    "habit to avoid first.",
    source=_MGX_SPEC,
)

#: Share of bay modules replaced in a year, an estimate.
REPLACEMENTS_PER_YEAR = 0.05

#: What the picker offers; the first four rows are the table.
HABITS = [
    ("replacements", "Replacements only", 0),
    ("yearly", "One reseat a year", 1),
    ("monthly", "Reseat monthly to troubleshoot", 12),
    ("weekly", "Reseat weekly to troubleshoot", 52),
    ("quarterly", "Reseat every quarter", 4),
    ("fortnightly", "Reseat every two weeks", 26),
]
TABLE_IDS = ["replacements", "yearly", "monthly", "weekly"]

#: The step at which the assembly, and so its side of every mate, is new.
NEW_ASSEMBLY_PHASE = "swap-assembly"


class Habit(NamedTuple):
    replacements_per_year: float
    reseats_per_year: float

    @property
    def cycles_per_year(self) -> float:
        """Pulling a module and pushing one home is one cycle of the
        assembly's connector, whether the module is the same one or not."""
        return self.replacements_per_year + self.reseats_per_year


def cycles_by_step(trace: Sequence[AssembleState]) -> list[dict[str, int]]:
    """Cycles spent on the assembly's side of each internal join, at every
    step. A join costs a cycle each time it appears in ``mated_connections``
    after being absent. Joins already home when a trace opens count their
    factory mate, and a new assembly starts again from zero."""
    used = {cid: 0 for cid in _INTERNAL_IDS}
    before: set[str] = set()
    out = []
    for s in trace:
        if s.phase == NEW_ASSEMBLY_PHASE:
            used = {cid: 0 for cid in _INTERNAL_IDS}
        now = set(s.mated_connections)
        for cid in _INTERNAL_IDS:
            if cid in now and cid not in before:
                used[cid] += 1
        before = now
        out.append(dict(used))
    return out


def cycles_by_connection(trace: Sequence[AssembleState]) -> dict[str, int]:
    """The same count at the end of the trace."""
    return cycles_by_step(trace)[-1]


def binding_rating() -> Rating:
    """A reseat spends the IO mate and the liquid mate together, so the lower
    rating is the one that runs out."""
    return min(RATINGS, key=lambda r: r.cycles)


def years_to_budget(rate_per_year: float, rated: int, used: int = 0) -> float | None:
    """Years until ``rated`` cycles are spent; None if nothing spends them."""
    if rate_per_year <= 0:
        return None
    return max(0, rated - used) / rate_per_year


def with_wear(trace: list) -> list:
    """The trace with its two wear fields filled in from its own joins."""
    rated = binding_rating().cycles
    return [
        s.model_copy(update={"cycles_used_max": max(used.values()), "cycles_rated": rated})
        for s, used in zip(trace, cycles_by_step(trace))
    ]


def wear_budget() -> WearBudget:
    """What ``/api/assemble`` serves beside the default trace. Every row
    starts from one cycle used, the mate made when the tray was built."""
    rated = binding_rating().cycles
    rows = []
    for hid, label, reseats in HABITS:
        rate = Habit(REPLACEMENTS_PER_YEAR, reseats).cycles_per_year
        rows.append(
            WearRow(
                id=hid,
                label=label,
                reseats_per_year=reseats,
                cycles_per_year=round(rate, 2),
                years_to_budget=round(years_to_budget(rate, rated, 1), 1),
                in_table=hid in TABLE_IDS,
            )
        )
    return WearBudget(
        ratings=[*RATINGS, EDGE_RATING],
        cycles_rated=rated,
        factory_cycles=1,
        replacements_per_year=REPLACEMENTS_PER_YEAR,
        rows=rows,
        note=L(
            novice=(
                "Every time a part is pulled out and pushed back, the sockets "
                "on the middle board wear a little. A cable with a worn plug "
                "can be thrown away. These sockets are part of the board that "
                "everything else plugs into. Makers test a connector to a "
                "number of uses, called its rating. Reaching that number does "
                "not mean it breaks that day, so read the years as a budget "
                "being spent and not as a date when the part fails. The "
                "200-use rating and the 5% replacement rate are estimates. Dirt and "
                "poor alignment cause wear too, and they are not counted."
            ),
            standard=(
                "A worn cable can be replaced on its own, but these connectors "
                "belong to the midplane assembly. Replacing failed modules "
                "barely touches the budget. Reseating a bay as a routine "
                "troubleshooting step is what spends it. A rating is a tested "
                "minimum, not a cliff, so the years show budget spent and not "
                "a failure date. The 200-cycle rating and the 5% replacement rate are "
                "estimates. Alignment and cleanliness also matter and are not "
                "modelled."
            ),
            expert=(
                "Rating = tested minimum, not a failure date. 200 cycles and the "
                "5% replacement rate are estimates; alignment and "
                "contamination unmodelled. Reseats dominate."
            ),
        ),
    )
