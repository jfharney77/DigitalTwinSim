"""FastAPI app: serves the R770 server anatomy, power-on trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, POWERON_INTRO, POWERON_INTRO_TITLE
from .catalog import CATALOG
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    NodeAnatomy,
    PowerOnResponse,
    RepairResponse,
    ScenarioInfo,
    UseCase,
)
from .scenarios import (
    DEFAULT_SCENARIO,
    INTRO_TITLES,
    INTROS,
    SCENARIOS,
    SIMULATE,
)
from .tour import TOUR_RESPONSE
from .viz import REPAIR_VIZ, VIZ
from .usecases import USE_CASES

app = make_app(
    title="PowerEdge R770 Inside",
    frontend_port=5227,
)


@app.get("/api/anatomy", response_model=NodeAnatomy)
def get_anatomy(level: int = Level) -> NodeAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/poweron", response_model=PowerOnResponse | RepairResponse)
def get_poweron(
    level: int = Level, scenario: str = DEFAULT_SCENARIO
) -> PowerOnResponse | RepairResponse:
    """The power-on trace. ``?scenario=hpm-replaced`` or ``scm-replaced``
    serves a board replacement instead (``app/scenarios.py``)."""
    if scenario in SIMULATE:
        return leveled(
            RepairResponse(
                scenario=scenario,
                trace=SIMULATE[scenario](),
                viz=REPAIR_VIZ,
                intro_title=INTRO_TITLES[scenario],
                intro=INTROS[scenario],
            ),
            level,
        )
    if scenario != DEFAULT_SCENARIO:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    return leveled(
        PowerOnResponse(
            trace=simulate(),
            viz=VIZ,
            intro_title=POWERON_INTRO_TITLE,
            intro=POWERON_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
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
