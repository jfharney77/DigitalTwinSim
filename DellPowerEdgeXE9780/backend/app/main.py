"""FastAPI app: serves the XE9780 server anatomy, power-on trace, catalog,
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
    ScenarioInfo,
    ScenarioPowerOnResponse,
    UseCase,
)
from .scenarios import INTROS, REPAIRS, SOURCES, scenario_infos
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import SCENARIO_VIZ, VIZ

app = make_app(
    title="PowerEdge XE9780 Inside",
    frontend_port=5239,
)


@app.get("/api/anatomy", response_model=NodeAnatomy)
def get_anatomy(level: int = Level) -> NodeAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/poweron", response_model=ScenarioPowerOnResponse | PowerOnResponse)
def get_poweron(level: int = Level, scenario: str | None = None) -> PowerOnResponse:
    """The power-on trace. ``?scenario=<id>`` plays a failure instead (ids
    from ``/api/scenarios``)."""
    if scenario is not None:
        if scenario not in INTROS:
            raise HTTPException(
                status_code=404,
                detail=f"unknown scenario {scenario!r}; see /api/scenarios",
            )
        title, intro = INTROS[scenario]
        return leveled(
            ScenarioPowerOnResponse(
                trace=simulate(scenario),
                viz=SCENARIO_VIZ,
                intro_title=title,
                intro=intro,
                repairs=REPAIRS,
                sources=SOURCES,
            ),
            level,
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
