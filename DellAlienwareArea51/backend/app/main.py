"""FastAPI app: serves the Alienware Area-51 anatomy, airflow trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from typing import Union

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, AIRFLOW_INTRO, AIRFLOW_INTRO_TITLE
from .catalog import CATALOG
from .engine import (
    CLOG_INTRO,
    CLOG_INTRO_TITLE,
    CLOGGED,
    SCENARIOS,
    SESSION,
    clog_symptoms,
    layouts,
    simulate,
    simulate_clog,
)
from .leveling import leveled, leveled_all
from .models import (
    AirflowResponse,
    CatalogCategory,
    ClogResponse,
    Scenario,
    TowerAnatomy,
    UseCase,
)
from .tour import TOUR_RESPONSE
from .viz import CLOG_VIZ, VIZ
from .usecases import USE_CASES

app = make_app(
    title="Alienware Area-51 Inside",
    frontend_port=5263,
)


@app.get("/api/anatomy", response_model=TowerAnatomy)
def get_anatomy(level: int = Level) -> TowerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/airflow", response_model=Union[ClogResponse, AirflowResponse])
def get_airflow(
    level: int = Level,
    scenario: str = Query(SESSION, description="A scenario id from /api/scenarios"),
) -> AirflowResponse:
    """The session trace, or ``?scenario=clogged-bottom-filter``: the peak
    load with the floor filter filling up, the fans catching up, and the
    filter cleaned."""
    if scenario not in (SESSION, CLOGGED):
        raise HTTPException(404, f"unknown scenario {scenario!r}; see /api/scenarios")
    if scenario == CLOGGED:
        return leveled(
            ClogResponse(
                trace=simulate_clog(),
                viz=CLOG_VIZ,
                layouts=layouts(),
                intro_title=CLOG_INTRO_TITLE,
                intro=CLOG_INTRO,
                symptoms=clog_symptoms(),
            ),
            level,
        )
    return leveled(
        AirflowResponse(
            trace=simulate(),
            viz=VIZ,
            layouts=layouts(),
            intro_title=AIRFLOW_INTRO_TITLE,
            intro=AIRFLOW_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[Scenario])
def get_scenarios(level: int = Level) -> list[Scenario]:
    """The selectable traces, the normal session first."""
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
