"""FastAPI app: serves the DM5500 map, the capacity trace and its other
order of work, catalog, use cases, and narrated tour. All content is static
data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, CAPACITY_INTRO, CAPACITY_INTRO_TITLE
from .catalog import CATALOG
from .engine import ARITHMETIC, simulate
from .leveling import leveled, leveled_all
from .models import (
    ApplianceAnatomy,
    CapacityResponse,
    CatalogCategory,
    ScenarioInfo,
    UseCase,
)
from .scenarios import INTROS, SCENARIOS, scenario_infos, simulate_scenario
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell PowerProtect DM5500",
    frontend_port=5347,
)


@app.get("/api/anatomy", response_model=ApplianceAnatomy)
def get_anatomy(level: int = Level) -> ApplianceAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/capacity", response_model=CapacityResponse)
def get_capacity(level: int = Level, scenario: str | None = None) -> CapacityResponse:
    """The trace: one appliance from 24 to 256 TB, cache SSD first.
    ``?scenario=<id>`` plays another order (ids from ``/api/scenarios``); the
    default trace is the same whether or not one is ever asked for."""
    if scenario is not None:
        if scenario not in SCENARIOS:
            raise HTTPException(
                status_code=404,
                detail=f"unknown scenario {scenario!r}; see /api/scenarios",
            )
        title, intro = INTROS[scenario]
        return leveled(
            CapacityResponse(
                trace=simulate_scenario(scenario),
                viz=VIZ,
                arithmetic=ARITHMETIC,
                scenario=scenario,
                intro_title=title,
                intro=intro,
            ),
            level,
        )
    return leveled(
        CapacityResponse(
            trace=simulate(),
            viz=VIZ,
            arithmetic=ARITHMETIC,
            intro_title=CAPACITY_INTRO_TITLE,
            intro=CAPACITY_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The other order the same parts can be fitted in."""
    return leveled_all(scenario_infos(), level)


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
