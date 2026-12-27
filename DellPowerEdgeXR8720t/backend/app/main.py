"""FastAPI app: serves the XR8720t sled anatomy, cell-site bring-up trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, CELLSITE_INTRO, CELLSITE_INTRO_TITLE
from .cages import cage_jobs, transport_links_up
from .catalog import CATALOG
from .engine import SITE, site_arithmetic
from .leveling import leveled, leveled_all
from .holdover import (
    BUDGET_SOURCE,
    NEIGHBOUR_CELL_LIMIT_S,
    OSCILLATORS,
    RATING_SOURCE,
    SYNCE_RESIDUAL,
    TDD_BUDGET_S,
    X0_S,
    rating_reads,
    table,
)
from .models import (
    CagesResponse,
    CatalogCategory,
    CellSiteResponse,
    HoldoverResponse,
    ReachResponse,
    ScenarioInfo,
    SledAnatomy,
    UseCase,
)
from .reach import reach_response
from .scenarios import BASELINE, SCENARIOS, SOURCES, simulate_scenario
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="PowerEdge XR8720t Inside",
    frontend_port=5238,
)


@app.get("/api/anatomy", response_model=SledAnatomy)
def get_anatomy(level: int = Level) -> SledAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/cellsite", response_model=CellSiteResponse)
def get_cellsite(
    level: int = Level,
    scenario: str = Query(BASELINE),
) -> CellSiteResponse:
    # ?scenario= selects a timing-loss trace (DCI-144); without it, or with
    # "baseline", this is the bring-up, byte-for-byte as before.
    try:
        trace = simulate_scenario(scenario)
    except KeyError:
        raise HTTPException(404, f"unknown scenario {scenario!r}") from None
    return leveled(
        CellSiteResponse(
            trace=trace,
            scenario=None if scenario == BASELINE else scenario,
            viz=VIZ,
            arithmetic=site_arithmetic(),
            intro_title=CELLSITE_INTRO_TITLE,
            intro=CELLSITE_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    return leveled_all(SCENARIOS, level)


@app.get("/api/holdover", response_model=HoldoverResponse)
def get_holdover() -> HoldoverResponse:
    """The closed-form holdover table behind the timing-loss scenarios."""
    return HoldoverResponse(
        budget_ns=TDD_BUDGET_S * 1e9,
        neighbour_cell_limit_ns=NEIGHBOUR_CELL_LIMIT_S * 1e9,
        x0_ns=X0_S * 1e9,
        synce_residual=SYNCE_RESIDUAL,
        budget_source=BUDGET_SOURCE,
        rating_source=RATING_SOURCE,
        rows=table(),
        rating_reads=rating_reads(),
        oscillators=[
            {
                "name": o.name,
                "label": o.label,
                "y0": o.y0,
                "y0_range": list(o.y0_range),
                "aging_per_day": o.aging_per_day,
                "aging_range": list(o.aging_range),
                "temp_coeff_per_c": o.temp_coeff_per_c,
                "temp_coeff_range": list(o.temp_coeff_range),
                "source": o.source,
            }
            for o in OSCILLATORS.values()
        ],
        note=(
            "Every oscillator figure, x0 and the SyncE residual are "
            "estimates chosen inside the ranges shown. The budget is read "
            "from public summaries, not the standards. The rating reads are "
            "an inference from this model, not a Microchip or Dell figure."
        ),
        sources=SOURCES,
    )


@app.get("/api/cages", response_model=CagesResponse)
def get_cages() -> CagesResponse:
    """Each cage's job and the transport links per step (DCI-311)."""
    return CagesResponse(
        cage_jobs=cage_jobs(),
        sectors=SITE["sectors"],
        transport_links_up={
            sid: [transport_links_up(s) for s in simulate_scenario(sid)]
            for sid in [sc.id for sc in SCENARIOS]
        },
    )


@app.get("/api/reach", response_model=ReachResponse)
def get_reach(level: int = Level) -> ReachResponse:
    """How far from its radios the sled may sit, and sleds at a hub (TI-036)."""
    return leveled(reach_response(), level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    """The narrated tour: steps, the region-to-layer map, and the map bounds.

    Pure data built once at import (``app/tour.py``); the frontend player owns
    the clock."""
    return leveled(TOUR_RESPONSE, level)
