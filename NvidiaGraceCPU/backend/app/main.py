"""FastAPI app: serves the Grace CPU Superchip node anatomy, rack-power trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import (
    ANATOMY,
    HERO_CAPTION,
    PREMISE,
    PREMISE_SOURCE,
    PREMISE_TITLE,
    WATTS_INTRO,
    WATTS_INTRO_TITLE,
)
from .capacity import (
    DIMM_BASE_GB,
    DIMM_FITTED_GB,
    WATTS_PER_ADDED_GB,
    CapacityResponse,
    capacity,
)
from .capplan import (
    ENERGY_PRICE,
    MEMORY_BOUND_M,
    NODE_COST,
    SLOTS,
    CapPlanResponse,
    Overlap,
    cap_plan,
)
from .catalog import CATALOG
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    NodeAnatomy,
    ScenarioInfo,
    UseCase,
    WattsResponse,
)
from .scenarios import (
    DEFAULT_SCENARIO_ID,
    SCENARIO_ID,
    SCENARIOS,
    simulate_memory_fault,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="NVIDIA Grace CPU Superchip Inside",
    frontend_port=5275,
)


@app.get("/api/anatomy", response_model=NodeAnatomy)
def get_anatomy(level: int = Level) -> NodeAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/watts", response_model=WattsResponse)
def get_watts(
    level: int = Level, scenario: str = DEFAULT_SCENARIO_ID
) -> WattsResponse:
    """The trace. With no ``scenario`` this is the rack being filled exactly
    as before; ``?scenario=memory-fault-on-module`` serves the failure trace,
    built by the same model."""
    if scenario == DEFAULT_SCENARIO_ID:
        trace = simulate()
    elif scenario == SCENARIO_ID:
        trace = simulate_memory_fault()
    else:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    return leveled(
        WattsResponse(
            trace=trace,
            viz=VIZ,
            intro_title=WATTS_INTRO_TITLE,
            intro=WATTS_INTRO,
            premise_title=PREMISE_TITLE,
            premise=PREMISE,
            hero_caption=HERO_CAPTION,
            premise_source=PREMISE_SOURCE,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces this twin can play: the happy path and its failure."""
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


# The counterfactual's map, for the side-by-side view (future_enhancements/12).
from .counterfactual import COUNTERFACTUAL, CounterfactualResponse  # noqa: E402


@app.get("/api/counterfactual", response_model=CounterfactualResponse)
def get_counterfactual(level: int = Level) -> CounterfactualResponse:
    return leveled(COUNTERFACTUAL, level)


@app.get("/api/capplan", response_model=CapPlanResponse)
def get_capplan(
    level: int = Level,
    overlap: Overlap = "roofline",
    m: float = Query(MEMORY_BOUND_M, ge=0.05, le=10),
    nodeCost: float = Query(NODE_COST, ge=0, le=1_000_000),
    energyPrice: float = Query(ENERGY_PRICE, ge=0, le=5),
    slots: int = Query(SLOTS, ge=1, le=96),
) -> CapPlanResponse:
    """Cap or count (DCI-198): the best clock for each node count under the
    rack budget, and whether more capped nodes beat fewer fast ones. The
    trace is not touched."""
    return leveled(cap_plan(overlap, m, nodeCost, energyPrice, slots), level)


@app.get("/api/capacity", response_model=CapacityResponse)
def get_capacity(
    level: int = Level,
    dimmGb: int = Query(DIMM_FITTED_GB, ge=DIMM_BASE_GB, le=5120),
    wPerGb: float = Query(WATTS_PER_ADDED_GB, ge=0, le=1),
) -> CapacityResponse:
    """Usable rack cores against GB per core (TI-126): where Grace's fixed
    capacity gives back its node advantage. The trace is not touched."""
    return leveled(capacity(dimmGb, wPerGb), level)
