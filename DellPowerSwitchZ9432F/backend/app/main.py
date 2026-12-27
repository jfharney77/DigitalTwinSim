"""FastAPI app: serves the Z9432F-ON chassis map, the optics trace and its
other builds, catalog, use cases, and narrated tour. All content is static data + a
pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, OPTICS_INTRO, OPTICS_INTRO_TITLE
from .catalog import CATALOG
from .engine import arithmetic, simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    ScenarioInfo,
    SwitchAnatomy,
    SwitchResponse,
    UseCase,
)
from .scenarios import INTROS, SCENARIOS, scenario_infos, simulate_scenario
from .tour import TOUR_RESPONSE
from .viz import VIZ
from .usecases import USE_CASES

app = make_app(
    title="Dell PowerSwitch Z9432F-ON",
    frontend_port=5322,
)


@app.get("/api/anatomy", response_model=SwitchAnatomy)
def get_anatomy(level: int = Level) -> SwitchAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/optics", response_model=SwitchResponse)
def get_optics(level: int = Level, scenario: str | None = None) -> SwitchResponse:
    """The trace: one switch on I/O-to-PSU airflow with four 20 W optics,
    on 200 to 240 V. ``?scenario=<id>`` plays another build (ids from
    ``/api/scenarios``); the default trace is the same whether or not one
    is ever asked for."""
    if scenario is not None:
        if scenario not in SCENARIOS:
            raise HTTPException(
                status_code=404,
                detail=f"unknown scenario {scenario!r}; see /api/scenarios",
            )
        title, intro = INTROS[scenario]
        return leveled(
            SwitchResponse(
                trace=simulate_scenario(scenario),
                viz=VIZ,
                arithmetic=arithmetic(scenario),
                scenario=scenario,
                intro_title=title,
                intro=intro,
            ),
            level,
        )
    return leveled(
        SwitchResponse(
            trace=simulate(),
            viz=VIZ,
            arithmetic=arithmetic(),
            intro_title=OPTICS_INTRO_TITLE,
            intro=OPTICS_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The other ways to order, fill and feed the switch."""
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
