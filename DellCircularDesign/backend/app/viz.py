"""What the shared chart components draw for DellCircularDesign.

Declarations only. The three destinations (reused, reclaimed, lost) are
fields of every step. The fourth band, mass still in the product, is not a
field: it is the cohort's mass less the three destinations, computed here
from the engine's own trace. ``tests/test_viz.py`` holds the flow to
``mass_kg`` on every step and, separately, requires that fourth band to be
the whole cohort before recovery and exactly zero from recovery on, which is
the engine's conservation identity (``reused + reclaimed + lost == mass``)
and not a restatement of the subtraction."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    LedgerFlowSpec,
    LedgerRowSpec,
    LedgerTotalSpec,
    TimelineSpec,
    Viz,
)

from .engine import simulate

COHORT = "Cohort mass"

IN_PRODUCT_KG = [
    float(s.mass_kg - s.reused_kg - s.reclaimed_kg - s.lost_kg) for s in simulate()
]

MATERIAL_LEDGER = LedgerFlowSpec(
    id="material",
    title="Where the cohort's mass is: every kilogram is counted, and some is lost",
    unit="kg",
    rows=[
        LedgerRowSpec(source=COHORT, sink="Still in the product", values=IN_PRODUCT_KG),
        LedgerRowSpec(source=COHORT, sink="Reused as parts", field="reusedKg"),
        LedgerRowSpec(source=COHORT, sink="Reclaimed as material", field="reclaimedKg"),
        LedgerRowSpec(source=COHORT, sink="Lost", field="lostKg"),
    ],
    totals=[LedgerTotalSpec(node=COHORT, side="source", field="massKg")],
)

CHARTS = [
    ChartSpec(
        fields=["reusedKg", "reclaimedKg", "lostKg"],
        unit="kg",
        title="The three destinations",
        labels=["reused as parts", "reclaimed as material", "lost"],
    ),
    ChartSpec(fields=["recycledInputPercent"], unit="%", labels=["recycled share of the input"]),
    ChartSpec(fields=["yearsInService"], unit="years", labels=["years in service"]),
    ChartSpec(fields=["repairs"], unit="repairs", labels=["repairs"]),
    ChartSpec(fields=["elapsedMonths"], unit="months", labels=["months since assembly"]),
]

VIZ = Viz(ledgers=[MATERIAL_LEDGER], charts=CHARTS, timeline=TimelineSpec())
