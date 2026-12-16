"""FastAPI app: serves the R9825 map, consolidation trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, CONSOLIDATE_INTRO, CONSOLIDATE_INTRO_TITLE
from .catalog import CATALOG
from .engine import arithmetic, simulate
from .fallback import FallbackResponse, HoldInputs, report
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    ConsolidateResponse,
    FaultResponse,
    NodeAnatomy,
    Scenario,
    UseCase,
)
from .scenarios import (
    CAPTION,
    CAPTION_TITLE,
    HEALTHY,
    LONE,
    MEMORY_PER_WORKLOAD_GB,
    SCENARIOS,
    TRACES,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import FAULT_VIZ, VIZ

app = make_app(
    title="PowerEdge R9825 Inside",
    frontend_port=5247,
)


@app.get("/api/anatomy", response_model=NodeAnatomy)
def get_anatomy(level: int = Level) -> NodeAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/consolidate", response_model=ConsolidateResponse | FaultResponse)
def get_consolidate(
    level: int = Level,
    scenario: str = Query(HEALTHY, description="A scenario id from /api/scenarios"),
    dimm: Literal["128", "256"] = Query(
        "256", description="one-of-two-fails only: DIMM size in GB, all 32 slots"
    ),
) -> ConsolidateResponse | FaultResponse:
    """The consolidation; without ``?scenario=`` it is exactly the project
    trace. ``lone-server-fails`` and ``one-of-two-fails`` are faults after it."""
    if scenario != HEALTHY:
        produce = TRACES.get(scenario)
        if produce is None:
            raise HTTPException(
                status_code=404,
                detail=f"unknown scenario {scenario!r}; see /api/scenarios",
            )
        # One server alone needs 256 GB DIMMs to hold the row at all.
        lone = scenario == LONE
        dimm_gb = 256 if lone else int(dimm)
        return leveled(
            FaultResponse(
                viz=FAULT_VIZ,
                trace=produce(dimm_gb),
                scenario=scenario,
                servers=1 if lone else 2,
                dimm_gb=dimm_gb,
                memory_per_workload_gb=MEMORY_PER_WORKLOAD_GB,
                intro_title=CAPTION_TITLE,
                intro=CAPTION,
            ),
            level,
        )
    return leveled(
        ConsolidateResponse(
            viz=VIZ, trace=simulate(),
            arithmetic=arithmetic(),
            intro_title=CONSOLIDATE_INTRO_TITLE,
            intro=CONSOLIDATE_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[Scenario])
def get_scenarios(level: int = Level) -> list[Scenario]:
    """The selectable traces, the consolidation first."""
    return leveled_all(SCENARIOS, level)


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


@app.get("/api/fallback", response_model=FallbackResponse)
def get_fallback(level: int = Level) -> FallbackResponse:
    """How long to keep the old row powered, at the illustrative defaults."""
    return leveled(report(HoldInputs()), level)


@app.post("/api/fallback", response_model=FallbackResponse)
def post_fallback(inputs: HoldInputs, level: int = Level) -> FallbackResponse:
    """The same, for the reader's own figures (the panel's sliders)."""
    return leveled(report(inputs), level)
